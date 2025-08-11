import network
import aioespnow, asyncio
from ubinascii import unhexlify, hexlify
from machine import Pin
import ujson 

class EspNow:

    ## Conexion de la esp con otras esp mediante el protocolo ESPNOW
    def __init__(self, inicio):
        # Peers, direcciones de dispositivos que se conectaran mediante espnow
        self.Peers_AD = {
            "QX1": b'\x08\xb6\x1f7\xfe\xac',
        }
        self.alias = list(self.Peers_AD.keys())
        self.Inicializado = False
        self.e = None
        self.inicio = inicio
        self.led = Pin(17, Pin.OUT)
        self.confirmacion = False
        self.mac = None
        self.buffer = {}
        self.expected_chunks = 2
        self.data = None
        self.stationEsp  = network.WLAN(network.STA_IF)
        self.stationEsp.active(True)
        self.ack = False
        

    def iniciarespNow(self):
        if self.inicio:
            # Inicio y configuracion del la conexion a WIFI
            self.e = aioespnow.AIOESPNow()
            self.e.active(True)
            self.Inicializado = True
        else:
            self.Inicializado = False
            
        return self.Inicializado
    
    def finalizar(self):
        # DEsconexion del WIFI para permitir la conexion a WIFI
        try:
            if self.e:
                self.e.active(False)  # Apagar ESP-NOW
                self.e = None

            if self.stationEsp:
                self.stationEsp.active(False)  # Apagar WiFi para que se pueda reiniciar
                self.stationEsp = None

            self.Inicializado = False
            print("ESP-NOW y WiFi desactivados correctamente.")
            return True
        except Exception as ex:
            print("Error al apagar ESP-NOW:", ex)
            return False

            
    def registrarPeers(self):
        # Registro de dispositivos que se conectaran por ESPNOW
        if not self.Inicializado:
            return
        # Los peers se encuentran en una lista para hacer el registro de forma automatizada
        for nombre in self.alias:
            mac = self.Peers_AD[nombre]
            try:
                self.e.add_peer(mac)
                
            except OSError as err:
                if err.args[0] == -12395:
                    print(f"Peer ya estaba registrado: {nombre}")
                else:
                    raise

    async def escuchar(self):
        # Función asincrona para poder escuchar mensajes entrantes en la comunicación, esta funció
        # no bloque a la ejecucución de las demás funciones.
        if not self.Inicializado:
           
            return
        async for mac, msg in self.e:
            # Manejo de los mensajes y los peers que envian 
        
            try:
                idx = msg[0]                  # Índice del fragmento
                data = msg[1:]                # Contenido real
                self.buffer[idx] = data       # Guardar fragmento
                self.mac = mac                # Guardar MAC del remitente

                
                self.confirmacion = True
                if len(self.buffer) == self.expected_chunks:
                    # Ordenar y ensamblar
                    full_data = b''.join(self.buffer[i] for i in sorted(self.buffer))
                    try:
                        json_obj = ujson.loads(full_data.decode('utf-8'))
                        self.data = json_obj
                        
                        for key, value in json_obj.items():
                            print(f"  {key}: {value}")
                        
                        
                        await self.enviar_ack()
                        

                    except Exception as e:
                        print(" Error al decodificar JSON:", e)

                    # Reiniciar buffer
                    self.buffer.clear()

            except Exception as e:
                print("Error al procesar fragmento:", e)
# 
    async def enviar_ack(self):
        # Confirmación de la recepción del mensaje, se envia la cadana ACK a todas las direcciones 
        # MAC de las que se resiven mensajes
        if self.mac:
            
            await self.e.asend(self.mac, b"ACK")
            


#  
# async def main():
#     
#     nodo = EspNow(True)
#     nodo.iniciarespNow()
#     nodo.registrarPeers()
#     await nodo.escuchar()
# 
# asyncio.run(main())
