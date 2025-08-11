from machine import UART
import uasyncio as asyncio
from machine import SoftI2C, Pin
from time import sleep

class Sensor():
    """
    Clase para manejar distintos sensores de gases y partículas, soportando protocolos UART e I2C.

    Atributos:
        I2C_ADDR (int): Dirección I2C del sensor CO2.
        REG_MEAS_MODE (int): Registro para configurar el modo de medición.
        REG_START_SINGLE (int): Registro para iniciar medición única.
        REG_CO2_MSB (int): Registro del byte alto de CO2.
        REG_CO2_LSB (int): Registro del byte bajo de CO2.
        id (int): Identificador del sensor (1=VOC, 2=CO2, 3=PM).
        protocolo (str): Protocolo de comunicación ("UART" o "I2C").
        tx (int): Pin de transmisión (UART) o SDA (I2C).
        rx (int): Pin de recepción (UART) o SCL (I2C).
        MedicionDato (dict): Última medición válida obtenida.
    """

    I2C_ADDR = 0x68
    REG_MEAS_MODE = 0x95
    REG_START_SINGLE = 0xC3
    REG_CO2_MSB = 0x06
    REG_CO2_LSB = 0x07

    def __init__(self, id, protocolo, tx, rx):
        """
        Inicializa el sensor con los parámetros indicados y define diccionarios para interpretación de datos.

        Args:
            id (int): Identificador del sensor.
            protocolo (str): Protocolo de comunicación ("UART" o "I2C").
            tx (int): Pin TX para UART o SDA para I2C.
            rx (int): Pin RX para UART o SCL para I2C.
        """
        self.id = id
        self.tx = tx
        self.rx = rx
        self.protocolo = protocolo
        self.MedicionDato = None

        # Mapas para interpretar IDs de gases y unidades
        self.GAS_NAMES = {0x17: "CH2O"}
        self.UNITS = {0x04: "ppm", 0x02: "mg/m³", 0x03: "%"}
        self.ID = {1: "VOC", 2: "CO2", 3: "PM"}

        self.uart = None
        self.response = None

    def getId(self):
        """
        Obtiene el nombre del sensor basado en su ID.

        Returns:
            tuple: (id, nombre_sensor)
        """
        sensor = self.ID.get(self.id, "ID desconocido")
        return self.id, sensor

    async def ejecutar_VOC(self):
        """
        Ejecuta la lectura asíncrona de un sensor VOC usando UART.

        Configura UART, espera datos, verifica integridad del paquete y extrae la concentración.

        Returns:
            dict: Mediciones con gas, concentración, unidad, rango completo y validez.
        """
        self.uart = UART(1, baudrate=9600, tx=self.tx, rx=self.rx)
        print("UART VOC iniciado (TX =", self.tx, ", RX =", self.rx, ")")
        await asyncio.sleep(5)

        while True:
            if self.uart.any():
                byte = self.uart.read(1)
                if byte and byte[0] == 0xFF:
                    resto = self.uart.read(8)
                    if not resto or len(resto) < 8:
                        print("Paquete incompleto luego del 0xFF")
                        continue

                    data = byte + resto

                    gas_id = data[1]
                    unidad_id = data[2]
                    decimales = data[3]
                    conc_hi = data[4]
                    conc_lo = data[5]
                    range_hi = data[6]
                    range_lo = data[7]
                    checksum = data[8]

                    concentration_raw = (conc_hi << 8) | conc_lo
                    try:
                        concentration = concentration_raw / (10 ** decimales)
                    except ZeroDivisionError:
                        concentration = concentration_raw

                    full_range = (range_hi << 8) | range_lo

                    checksum_calc = (0xFF - (sum(data[1:8]) & 0xFF) + 1) & 0xFF

                    if checksum != checksum_calc:
                        continue

                    gas_name = self.GAS_NAMES.get(gas_id, f"Gas desconocido (ID {gas_id})")
                    unidad = self.UNITS.get(unidad_id, f"Unidad desconocida (ID {unidad_id})")

                    self.MedicionDato = {
                        "gas": gas_name,
                        "concentracion": concentration,
                        "unidad": unidad,
                        "full_range": full_range,
                        "valido": True
                    }

                    print(self.MedicionDato)
                    return self.MedicionDato

            print("Esperando datos del sensor VOC...")
            await asyncio.sleep(20)

    def _calculate_checksum(self, data):
        """
        Calcula el checksum para comandos UART.

        Args:
            data (list[int]): Lista de bytes para calcular el checksum.

        Returns:
            int: Valor checksum.
        """
        CS = (65536 - sum(data)) % 256
        return CS

    async def disable_auto_send(self):
        """
        Desactiva el envío automático de datos del sensor (comando UART).

        Returns:
            bytes: Respuesta recibida del sensor.
        """
        cmd = [0x68, 0x01, 0x20]  # 0x20 = disable auto-send
        cmd.append(self._calculate_checksum(cmd))
        self.uart.write(bytearray(cmd))
        await asyncio.sleep(1)
        return self.uart.read()

    async def start_measurement(self):
        """
        Inicia la medición en el sensor (comando UART).

        Returns:
            bytes|None: Respuesta del sensor si existe, sino None.
        """
        cmd = [0x68, 0x01, 0x01]
        checksum = self._calculate_checksum(cmd)
        full_cmd = cmd + [checksum]

        self.uart.write(bytearray(full_cmd))
        await asyncio.sleep(1)

        if self.uart.any():
            self.response = self.uart.read()
            return self.response
        return None

    def stop_measurement(self):
        """
        Detiene la medición en el sensor (comando UART).
        """
        cmd = [0x68, 0x01, 0x02]
        cmd.append(self._calculate_checksum(cmd))
        self.uart.write(bytearray(cmd))

    async def read_particle_measurement(self):
        """
        Lee la medición de partículas PM2.5 y PM10.

        Returns:
            dict|None: Diccionario con las mediciones PM2.5 y PM10 o None si error.
        """
        cmd = [0x68, 0x01, 0x04]
        cmd.append(self._calculate_checksum(cmd))
        self.uart.write(bytearray(cmd))
        await asyncio.sleep(1)

        response = self.uart.read()
        if response and len(response) >= 8 and response[0] == 0x40:
            pm25 = response[3] * 256 + response[4]
            pm10 = response[5] * 256 + response[6]
            return {"PM2.5": pm25, "PM10": pm10}
        return None

    async def ejecutar_PM(self):
        """
        Ejecuta la lectura asíncrona de sensor de partículas PM usando UART.

        Inicializa UART, configura sensor, obtiene mediciones y detiene el sensor.

        Returns:
            dict|None: Resultado con mediciones PM o None si no se pudo obtener.
        """
        self.uart = UART(2, baudrate=9600, bits=8, parity=None, stop=1, tx=self.tx, rx=self.rx)
        self.uart.init()
        await asyncio.sleep(1)
        await self.disable_auto_send()
        await self.start_measurement()
        if self.response == b'\xA5\xA5':
            await asyncio.sleep(6)
            resultado = await self.read_particle_measurement()
            self.stop_measurement()
            print(resultado)
            return resultado

    # Métodos para sensores con comunicación I2C (ej. CO2)

    def _read_register(self, reg):
        """
        Lee un registro del sensor mediante I2C.

        Args:
            reg (int): Dirección del registro.

        Returns:
            int: Valor leído.
        """
        return int.from_bytes(self._i2c.readfrom_mem(self.I2C_ADDR, reg, 1), 'little')

    def _write_register(self, reg, value):
        """
        Escribe un valor en un registro del sensor mediante I2C.

        Args:
            reg (int): Dirección del registro.
            value (int): Valor a escribir.
        """
        self._i2c.writeto_mem(self.I2C_ADDR, reg, bytes([value]))

    async def restart_sensor(self):
        """
        Reinicia el sensor apagándolo y volviéndolo a encender.

        Nota: Este método es asíncrono y usa asyncio.sleep.
        """
        self._enable.value(0)
        await asyncio.sleep(1)
        self._enable.value(1)
        await asyncio.sleep(1)

    def set_single_mode(self):
        """
        Configura el sensor en modo de medición única.
        """
        self._write_register(self.REG_MEAS_MODE, 0x01)
        self.restart_sensor()

    def start_single_measurement(self):
        """
        Inicia la medición única en el sensor.
        """
        self._write_register(self.REG_START_SINGLE, 0x01)

    def read_co2(self):
        """
        Lee el valor de CO2 del sensor combinando bytes alto y bajo.

        Returns:
            int: Concentración de CO2 en ppm.
        """
        msb = self._read_register(self.REG_CO2_MSB)
        lsb = self._read_register(self.REG_CO2_LSB)
        return (msb << 8) | lsb
    
    async def ejecutar_CO2(self):
        """
        Ejecuta la medición asíncrona de CO2 usando protocolo I2C.

        Inicializa el bus I2C, configura el sensor y obtiene la concentración.

        Returns:
            dict: Mediciones con gas "CO2", concentración, unidad y validez.
        """
        if self.protocolo == "I2C":
            self._i2c = SoftI2C(sda=Pin(self.tx), scl=Pin(self.rx), freq=100000)
            self._enable = Pin(18, Pin.OUT)
            self._enable.value(1)
            await asyncio.sleep(1)
            if self.I2C_ADDR not in self._i2c.scan():
                raise Exception("Sensor no encontrado en bus I2C.")

        self.set_single_mode()
        await asyncio.sleep(1)
        self.start_single_measurement()
        await asyncio.sleep(5)
        co2 = self.read_co2()
        self.MedicionDato = {
            "gas": "CO2",
            "concentracion": co2,
            "unidad": "ppm",
            "valido": True
        }
        print(self.MedicionDato)
        return self.MedicionDato