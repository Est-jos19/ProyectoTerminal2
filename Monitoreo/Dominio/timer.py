import time, uasyncio as asyncio  # Usa uasyncio en MicroPython

class Timer:
    """Clase para llevar el manejo del tiempo de encendido y tiempo necesario para hacer el muestreo"
    
    Atributos: TIEMPO_ON es el tiempo en el que el sistema se mantendra encendido, TIEMPO_PARA_MUESTRA representa el tiempo
    que debe esperar el siste para poder tomar datos.
     estadoMuestreo y estadoEncendido son banderas para identificar cuando se termina el tiempo """
    TIEMPO_ON = 24000
    TIEMPO_PARA_MUESTRA = 18000
    
    def __init__(self):
        self.estadoMuestreo = False
        self.estadoEncendido = True
        self.start = time.ticks_ms()

    async def countEncendido(self ):
        """"
        Contador asincrono para verificar el estado del tiempo de encendido
        """
        while True:
            now = time.ticks_ms()
            self.counter1 = time.ticks_diff(now, self.start)

            if self.counter1 < Timer.TIEMPO_ON:
                self.estadoEncendido = True
            else:
                self.estadoEncendido = False
                

            await asyncio.sleep_ms(100)

    async def count3min(self):
        """
        Contador asincrono para verificar el estado de calentamineto de los sensores
        """
        while True:
            now = time.ticks_ms()
            self.counter2 = time.ticks_diff(now, self.start)

            if self.counter2 < Timer.TIEMPO_PARA_MUESTRA:
                self.estadoMuestreo = False
                
            else:
                self.estadoMuestreo = True
                #print("Estamos tomando datos")

            await asyncio.sleep_ms(100)

