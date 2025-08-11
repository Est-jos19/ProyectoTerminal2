import network
import ujson
import uasyncio as asyncio
from umqtt.robust import MQTTClient

class WIFI:

    ## Atributos necesarios para la conexion WIFI y MQTT, modificar cuando cambie la red de itnternet
    SSID = 'Totalplay-25B1'
    PASSWORD = '25B17874SxjNj743'
    #SSID = 'linksys-lini-2'
    #PASSWORD = 'labinvneuimat170!'
    #IPBROKER = '192.168.100.37'
    IPBROKER =  "3b19c16175604ad4adbb29167751d23d.s1.eu.hivemq.cloud" 
    #TOPIC  = "CENTRAL"
    CLIENTID = "CentralMonitoreo"
    PORT = 8883  # SSL
    USER = "centralESP"
    MQTT_PASSWORD = "Central25I"
    #MQTT_CLIENT_ID = "ESP32_CLIENT_SSL"
    TOPIC = b"CENTRAL"

    def __init__(self):
        
        
        self.client = None

    async def conectar_wifi(self):
        self.station = network.WLAN(network.STA_IF)

        #  Reinicia la interfaz por seguridad
        self.station.active(False)
        await asyncio.sleep(0.2)
        self.station.active(True)
        await asyncio.sleep(0.2)

        # Evita llamada doble a connect
        if not self.station.isconnected():
            print(" Conectando al WiFi...")
            try:
                self.station.connect(WIFI.SSID, WIFI.PASSWORD)
            except OSError as e:
                print("Error al iniciar conexión:", e)
                return False

            # Espera hasta que se conecte (timeout 5s)
            for _ in range(50):  # 50 × 0.1 = 5 segundos
                if self.station.isconnected():
                    print(" Conectado a WiFi:", self.station.ifconfig())
                    return True
                await asyncio.sleep(0.1)

            print(" Timeout: no se conectó al WiFi.")
            return False

        else:
            print("Ya conectado a WiFi:", self.station.ifconfig())
            return True


    async def conectar_broker(self):
        # Conexion al broker cunado la conexion se True
        if self.client is not None:
            try:
                self.client.ping()
                print("Ya conectado al broker MQTT.")
                return True
            except:
                print("Broker desconectado, intentando reconectar...")

        print("Conectando al broker MQTT...")
        try:
            #Conexion al broker con atributos globales
            self.client = MQTTClient(
                        client_id=WIFI.CLIENTID,
                        server=WIFI.IPBROKER,
                        port=WIFI.PORT,
                        user=WIFI.USER,
                        password=WIFI.MQTT_PASSWORD,
                        ssl=True,
                        ssl_params={"server_hostname": WIFI.IPBROKER}
                    )
            
            self.client.connect()
            print("Conectado al broker MQTT")
            return True
        except Exception as e:
            print(f"Error al conectar con el broker MQTT: {e}")
            self.client = None
            return False
        await asyncio.sleep(1)

    async def enviarWIFI(self, data):
        # Asegura que el cliente esté conectado
        if not self.client:
            print("MQTT no inicializado. Intentando conectar...")
            try:
                self.client = MQTTClient(
                        client_id=WIFI.CLIENTID,
                        server=WIFI.IPBROKER,
                        port=WIFI.PORT,
                        user=WIFI.USER,
                        password=WIFI.MQTT_PASSWORD,
                        ssl=True,
                        ssl_params={"server_hostname":WIFI.IPBROKER}
                    )
                self.client.connect()
                print("Conectado al broker MQTT.")
                await asyncio.sleep(1)
            except Exception as e:
                print("Error al conectar con el broker:", e)
                return

        try:
            self.client.ping()
        except Exception:
            print("MQTT desconectado. Reintentando conexión...")
            try:
                self.client.connect()
                await asyncio.sleep(1)
                print("Reconectado al broker MQTT.")
            except Exception as e:
                print("No se pudo reconectar:", e)
                return

        try:
            payload = ujson.dumps(data)
            self.client.publish(WIFI.TOPIC, payload, qos = 1)
            print(" Mensaje MQTT enviado:", payload)
            self.client.disconnect()
        except Exception as e:
            print("Error al enviar mensaje MQTT:", e)


