from Dominio.controladorAmbiente import ControladorAmbiente
from Dominio.sensor import Sensor
from Dominio.UART_PM import UART_PM
from UI.OLED import OLED
import asyncio
import time
import esp32
from machine import Pin, deepsleep, reset_cause
import machine

class App:
    """
    Clase APP que hace el manejo de las secuencias en el sistema, tiene como argumenti un objeto controlador
    Solamente cuenta con la secuencia local, pero cumple con los parametros para tener escalabilidad del sistema
    """
    def __init__(self, controlador):
        self.controlador = controlador


    async def secuenciaLocal(self):
        """"
        Secuencia local que lleva acabo la conexion y manejo de sensores y datos de forma asincrona, siempre y cuadno esten disponibles
        
        """
        self.controlador.conectEspNow()
        
        
        while True:
        
            
            if self.controlador.timer.estadoMuestreo:
                await self.controlador.tomarDatos()  # Ahora esperamos la operación
                await self.controlador.save_Data()
                self.controlador.evaluarLecturas()
                await self.controlador.mostrarDatosOLED()
                
                inicio = time.time()
                timeout = 10  # segundos

                while not self.controlador.espNow.confirmado:
                    await self.controlador.enviarDatos()
                    print("Intento enviar")
                    await asyncio.sleep(1)

                    # Verifica si ya pasaron 10 segundos
                    if time.time() - inicio > timeout:
                        print("No se pudo confirmar envío en 10 segundos.")
                        break

               
                self.controlador.espNow.confirmado = False

                if not self.controlador.timer.estadoEncendido:
                    print(" Me voy a apagar durante una hora.")
                    #self.controlador.display.apagar()
                    self.controlador.hibernacion()

            await asyncio.sleep(1)
            
            
    #async def secuenciaInterrrupcion(self):
        
        ## Aqui debo crear la oportunidad de hacer una interrupcion y mostrar el ultimo dato sensado
        
        
# async def main():
#     
#     sensor_voc = Sensor(1, "UART_VOC", 25, 26)
#     sensor_pm = Sensor(2, "UART_PM", 17, 16)
#     co2 = Sensor(2, "I2C", 4, 5) 
#     oled = OLED()
#     controlador = ControladorAmbiente(oled, sensor_voc, sensor_pm, co2)
#     app = App(controlador)
#     
# 
#     asyncio.create_task(controlador.timer.count3min())
#     asyncio.create_task(controlador.timer.countEncendido())
#     asyncio.create_task(controlador.espNow.escuchar())
#     await app.secuenciaLocal()
# 
# asyncio.run(main())