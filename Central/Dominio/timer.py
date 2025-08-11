import time, uasyncio as asyncio  # Usa uasyncio en MicroPython

class Timer:
    
    TIEMPO_ON = 24000*4
    TIEMPO_PARA_MUESTRA = 180000
    
    def __init__(self):
        self.estadoMuestreo = False
        self.estadoEncendido = True
        self.start = time.ticks_ms()

    async def countEncendido(self ):
        while True:
            now = time.ticks_ms() # Uso de ticks para no parar el flujo del programa
            self.counter1 = time.ticks_diff(now, self.start)

            if self.counter1 < Timer.TIEMPO_ON: #Validacion para que el sistema este encendido
                self.estadoEncendido = True
            else:
                self.estadoEncendido = False
                

            await asyncio.sleep_ms(100)

    async def count3min(self):
        while True:
            now = time.ticks_ms()
            self.counter2 = time.ticks_diff(now, self.start)

            if self.counter2 < Timer.TIEMPO_PARA_MUESTRA: #Validación para el dato de muestra
                self.estadoMuestreo = False
                
            else:
                self.estadoMuestreo = True

            await asyncio.sleep_ms(100)


