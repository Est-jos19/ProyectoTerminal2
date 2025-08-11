from Dominio.controladorCentral import ControladorCentral

import asyncio, time

class App:
    # Clase que define los posibles casos para el control del sistema, cuenta con el ciclo principal
    # y la secuencia de WIF, estos metodos permiten que la conexión no tenga problemas de estabilidad
    def __init__(self, controlador):
        self.controlador = controlador
        self.controlador.iniciar_esp_now()
        self.conectado = False
        self.tarea_espnow = None

    async def ciclo_principal(self):
        # Ciclo principal del sistema, donde se inicia la conexión ESPNOW y se inicia a escuchar los mensajes
        # mediante el sistema este encendido, hace el cotrol de los mensajes recibidos pra guardarslos, cuando se
        # tiene confirmación del almacenamiento de los datos se incia la secuencia WIFI para desconcetar la conexión 
        # ESPNOW e iniciar WIFI, se mandan los mensajes hacia el broker
        self.tarea_espnow = asyncio.create_task(self.controlador.esp_now.escuchar())
     
        while self.controlador.timer.estadoEncendido:
            if self.controlador.esp_now.confirmacion and self.controlador.esp_now.data:
              
                
               
                if self.tarea_espnow:
                    print("Cancelando tarea ESP-NOW...")
                    self.tarea_espnow.cancel()
                    try:
                        await self.tarea_espnow
                    except asyncio.CancelledError:
                        print("Tarea ESP-NOW cancelada correctamente.")
                
                self.conectado = await self.controlador.connectWIFI()
                
                # 3. Si hay WiFi, envía datos
                if not self.conectado:
                    await self.secuenciaWIFI()
                    break
                else:
                    print(" Sin WiFi. Guardando localmente...")
                    self.controlador.guardar_datos()
                    break
                
                # Resetea flags para nuevo mensaje
                self.controlador.esp_now.confirmacion = False
            
            await asyncio.sleep(0.1)  # Evita saturación de CPU

        print("Timer apagado. Hibernando...")
        self.controlador.hibernacion()

    async def secuenciaWIFI(self):
        try:
            await self.controlador.enviar_datos_mqtt()
            if self.controlador.mqttConf:
                print(" Datos enviados al broker!")
            else:
                print("Falló MQTT. Guardando localmente...")
                self.controlador.guardar_datos()
        except Exception as e:
            print("Error en WiFi:", e)