import asyncio
from appMonitoreo import App
from Dominio.controladorAmbiente import ControladorAmbiente
from Dominio.sensor import Sensor
from UI.OLED import OLED
import esp32
from machine import Pin, reset_cause, DEEPSLEEP_RESET
import machine

async def main():
    
    """Clase main que permite que cuando la esp recibe alimentación o sale de un estado de hibernación
    se pueda ejecutar la secuencia local.
    Crea tareas secuendarias asincronas para no bloquear la ejecución principal
    """

    sensor_voc = Sensor(1, "UART_VOC", 25, 26)
    sensor_pm = Sensor(2, "UART_PM", 17, 16)
    co2 = Sensor(2, "I2C", 4, 5) 
    oled = OLED()
    controlador = ControladorAmbiente(oled, sensor_voc, sensor_pm, co2)
    app = App(controlador)
    

    asyncio.create_task(controlador.timer.count3min())
    asyncio.create_task(controlador.timer.countEncendido())
    asyncio.create_task(controlador.espNow.escuchar())
    await app.secuenciaLocal()

if __name__ == "__main__":
    asyncio.run(main())