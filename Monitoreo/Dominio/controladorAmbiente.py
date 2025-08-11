from Dominio.alertas import Alertas
from Dominio.espNow_monitoreo import EspNow
from Dominio.sensor import Sensor
from Dominio.timer import Timer
from machine import deepsleep
from UI.OLED import OLED
import ujson, time
from machine import Pin, RTC
import asyncio
import esp32

class ControladorAmbiente:
    """
    Clase principal para controlar el monitoreo ambiental usando sensores de CO2, PM y VOC,
    gestionar la pantalla OLED, alertas, temporizadores y comunicación ESP-NOW.
    """

    def __init__(self, oled: OLED, VOC: Sensor, PM: Sensor, CO2: Sensor):
        """
        Inicializa el controlador con sensores y dispositivos.

        :param oled: Instancia de pantalla OLED para mostrar datos.
        :param VOC: Sensor de Compuestos Orgánicos Volátiles.
        :param PM: Sensor de Material Particulado.
        :param CO2: Sensor de dióxido de carbono.
        """
        self.sensores = {
            "CO2": CO2,
            "PM": PM,
            "VOC": VOC
        }
        self.RTC = RTC()                 # Reloj en tiempo real para timestamps
        self.display = oled              # Instancia de pantalla OLED
        self.ultimos_datos = None       # Últimos datos recibidos (no utilizado explícitamente)
        self.timer = Timer()             # Temporizador para muestreo y control
        self.alerta = Alertas()          # Gestión de alertas según datos
        self.datos_sensores = {}        # Diccionario para almacenar datos de sensores
        self.espNow = EspNow(True)      # Instancia para comunicación ESP-NOW activada
        self.mediciones = {}            # Registro histórico de mediciones (estructura no mostrada)
        #self.pin_interrupcion = Pin(19, Pin.IN)  # Pin para interrupciones (comentado)
        #self.pin_interrupcion.irq(trigger=Pin.IRQ_RISING, handler=self.callback_interrupcion)
        self.mostrar_datos_flag = False # Flag para controlar muestra de datos en OLED

    def evaluarTimer3min(self):
        """
        Evalúa el estado del temporizador de muestreo (3 minutos).
        Si el muestreo no está activo, muestra pantalla de inicio y evalúa temporizador.
        :return: Resultado de evaluarTimer3min() del temporizador.
        """
        if self.timer.estadoMuestreo == False:
            self.display.iniciando()
            return self.timer.evaluarTimer3min()

    def callback_interrupcion(self, pin):
        """
        Callback para la interrupción externa en un pin.
        Crea una tarea asíncrona para mostrar datos en OLED.
        :param pin: Pin que generó la interrupción.
        """
        asyncio.create_task(self.mostrarDatosOLED())

    async def tomarDatos(self):
        """
        Toma datos de todos los sensores de forma asíncrona.
        Guarda las lecturas en el diccionario self.datos_sensores estructurado con valores, unidades y timestamp.
        Maneja protocolos UART para VOC y PM, e I2C para CO2.
        """
        self.display.tomar_data()
        self.datos_tomados = False
        timestamp = int(time.time())

        for nombre, sensor in self.sensores.items():
            if sensor.protocolo == "UART_VOC":
                lectura = await sensor.ejecutar_VOC()
                if lectura is not None:
                    self.datos_sensores[nombre] = {
                        "valor": lectura['concentracion'], 
                        "unidad": lectura['unidad'], 
                        "timestamp": timestamp,
                        "tipo_gas": lectura['gas'], 
                        "valido": lectura['valido']
                    }
                else:
                    self.datos_sensores[nombre] = {
                        "valor": None,
                        "unidad": "desconocida",
                        "timestamp": timestamp,
                        "tipo_gas": None,
                        "valido": False
                    }

            elif sensor.protocolo == "UART_PM":
                lectura = await sensor.ejecutar_PM()
                if lectura is not None:
                    self.datos_sensores[nombre] = {
                        "PM10": {
                            "valor": lectura['PM10'], 
                            "unidad": "ug/m3", 
                            "timestamp": timestamp
                        },
                        "PM2.5": {
                            "valor": lectura['PM2.5'], 
                            "unidad": "ug/m3", 
                            "timestamp": timestamp
                        }
                    }

            elif sensor.protocolo == "I2C":
                lectura = await sensor.ejecutar_CO2()
                if lectura is not None:
                    self.datos_sensores[nombre] = {
                        "CO2": {
                            "valor": lectura['concentracion'], 
                            "unidad": "ppm", 
                            "timestamp": timestamp
                        }
                    }
            else:
                print(f"Protocolo desconocido en el sensor {nombre}")
                self.datos_sensores[nombre] = None

            self.timer.counter2 = 0
        self.datos_tomados = True

    def mostrarDatos(self):
        """
        Imprime por consola los datos actuales de los sensores.
        """
        for nombre, valor in self.datos_sensores.items():
            print(f"{nombre}: {valor}")

    def evaluarLecturas(self):
        """
        Evalúa las lecturas más recientes almacenadas en self.mediciones para generar alertas.
        Solo considera la última lectura válida de cada sensor.
        """
        datos_recientes = {}
        for nombre, lecturas in self.mediciones.items():
            if lecturas:  # Si hay lecturas
                for lectura in reversed(lecturas):
                    if lectura is not None:
                        datos_recientes[nombre] = lectura
                        break

        self.alerta.generarAlerta(datos_recientes)

    def hibernacion(self):
        """
        Apaga la pantalla y pone el dispositivo en modo de suspensión profunda por 24 segundos.
        """
        self.display.apagar()
        deepsleep(24000)

    def conectEspNow(self):
        """
        Inicializa y registra los peers en ESP-NOW mostrando estado en pantalla.
        """
        self.display.conect_espNow()
        self.espNow.iniciarespNow()
        self.espNow.registrarPeers()
        self.display.conect_espNow()

    async def enviarDatos(self):
        """
        Envía los datos estructurados en self.datos_enviar a través de ESP-NOW
        utilizando el envío fragmentado para manejar tamaños grandes.
        """
        await self.espNow.enviar_fragmentado("Central", self.datos_enviar)

    async def estado_mensaje(self, timeout=2):
        """
        Espera un mensaje o confirmación durante un tiempo limitado.
        Si no recibe respuesta, informa timeout y resetea la confirmación.
        :param timeout: Tiempo máximo de espera en segundos (default 2).
        """
        try:
            await asyncio.wait_for(self.espNow.escuchar(), timeout=timeout)
        except asyncio.TimeoutError:
            print("No se recibió confirmación en estado_mensaje()")
        finally:
            self.confirmado = False

    async def save_Data(self, nombre_quirofano="Quirofano_1"):
        """
        Guarda los datos actuales de sensores en un archivo JSON.
        Reestructura la información por tipo para facilitar lectura.
        :param nombre_quirofano: Nombre del quirófano o ubicación para el archivo.
        """
        try:
            datos_formateados = {}
            datos_formateados[nombre_quirofano] = {}

            for nombre, lectura in self.datos_sensores.items():
                if nombre == "PM":
                    datos_formateados[nombre_quirofano][nombre] = {
                        "PM10": lectura.get("PM10", {}),
                        "PM2.5": lectura.get("PM2.5", {})
                    }
                else:
                    datos_formateados[nombre_quirofano][nombre] = lectura

            with open("Ultimos_datos.json", "w") as f:
                ujson.dump(datos_formateados, f)
                f.flush()

            print("Datos guardados en formato quirófano correctamente.")
        except Exception as e:
            print(f"Error al guardar datos: {e}")

        self.datos_enviar = datos_formateados

    async def mostrarDatosOLED(self):
        """
        Muestra los datos de sensores en la pantalla OLED.
        Maneja casos sin datos y limita el número de líneas mostradas.
        """
        try:
            if not self.datos_tomados:
                self.display.mostrar_datos(["Esperando datos..."])
                return

            lista_datos = []

            if not self.datos_sensores:
                raise ValueError("No hay datos disponibles para mostrar")

            # Formatea la presentación de los datos por tipo de sensor
            if "CO2" in self.datos_sensores:
                co2 = self.datos_sensores["CO2"].get("CO2", {})
                linea = f"CO2: {co2.get('valor', 'N/A')}{co2.get('unidad', '')}"
                lista_datos.append(linea)

            if "VOC" in self.datos_sensores:
                voc = self.datos_sensores["VOC"]
                linea = f"VOC: {voc.get('valor', 'N/A')}{voc.get('unidad', '')}"
                lista_datos.append(linea)

            if "PM" in self.datos_sensores:
                pm = self.datos_sensores["PM"]
                pm25 = pm.get("PM2.5", {})
                pm10 = pm.get("PM10", {})
                linea_pm25 = f"PM2.5: {pm25.get('valor', 'N/A')}{pm25.get('unidad', '')}"
                linea_pm10 = f"PM10: {pm10.get('valor', 'N/A')}{pm10.get('unidad', '')}"
                lista_datos.extend([linea_pm25, linea_pm10])

            if not lista_datos:
                lista_datos = ["Datos no válidos"]

            self.display.mostrar_datos(lista_datos[:6])  # Muestra hasta 6 líneas
            self.mostrar_datos_flag = False

        except Exception as e:
            print(f"Error mostrando datos en OLED: {e}")
            self.display.mostrar_datos(["Sin datos disponibles"])