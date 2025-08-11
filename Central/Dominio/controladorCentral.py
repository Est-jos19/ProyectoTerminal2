
from Dominio.timer import Timer
from Dominio.espNow import EspNow
from Dominio.base_datos import BD
import network
import ujson
from umqttsimple import MQTTClient
import asyncio
from machine import deepsleep
from Dominio.WIFI import WIFI

class ControladorCentral:
    # Controla todas la acciones que puede hacer el sistema, las agrupa para tener funciones generales
    _instancia = None
    SSID = 'Totalplay-25B1'
    PASSWORD = '25B17874SxjNj743'
    IPBROKER = '192.168.100.37'
    TOPIC = "CENTRAL"
    CLIENTID = "CentralMonitoreo"

    def __new__(cls, *args, **kwargs):
        if cls._instancia is None:
            cls._instancia = super(ControladorCentral, cls).__new__(cls)
        return cls._instancia

    def __init__(self):

        # Inicializa los objetos necesarios para poder funcionar
        if hasattr(self, '_ya_inicializado') and self._ya_inicializado:
            return
        
        self.timer = Timer()
        self.esp_now = EspNow(True)
        self.bd = BD()
        self.msg = None
        self.archivo = None
        self.mqttConf = False
        self.wifi = WIFI()
       

        self.client = None
        self.brokerConection = False

        self._ya_inicializado = True
        

    def iniciar_esp_now(self):
        # LLama los metodos sincronos de la clase ESPNOW para poder inciar la conexion
        self.esp_now.iniciarespNow()
        self.esp_now.registrarPeers()
        
    def endEspNow(self):
        # Cierrra la conexion por ESPNOW para poder iniciar la conexcion WIFI, hay un problema con
        # el manejo de la antena
        self.esp_now.finalizar()

    def guardar_datos(self):
        #Guarda los datos recibidos en los metodos escuchar en la memoria SD instanciada en la clase base de datos.
        self.bd.agregar_dato_json(self.esp_now.data)

    def leer_archivo(self):
        # Lee de forma sincrona los ultimos datos guardados en la memoria sd
        self.archivo = self.bd.leer_datos()

    async def connectWIFI(self):
        # Funcion asincrona no bloqueante para inciar la conexion a internet, esta función es necesaria que se 
        # inicie despues de que se deshabiita la conexion por ESPNOW
        try:
            while True:
                conectado_wifi = await self.wifi.conectar_wifi()
                
                if conectado_wifi:
                    conectado_mqtt = await self.wifi.conectar_broker()
                    break
                return True
        except Exception as e:
            print("No se pudo conectar:", e)
            
            
       

    async def enviar_datos_mqtt(self):
        # Envia datos mediante MQTT de forma asicnrona, cofnirmando la conexión a internet
        try:
            await self.wifi.enviarWIFI(self.esp_now.data)  # Usa el método que maneja reconexión
            self.mqttConf = True
        except Exception as e:
            print("Error al enviar datos por MQTT:", e)
            self.mqttConf = False


    def hibernacion(self):
        # Inicia la hibernación del sistema, usa la función deepsleep de micropython
        print("Entrando en hibernación...")
        deepsleep(24000)



