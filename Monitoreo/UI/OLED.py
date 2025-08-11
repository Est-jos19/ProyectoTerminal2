from machine import Pin, SoftI2C
import ssd1306
import time

class OLED:
    """
    Clase para manejar una pantalla OLED SSD1306 usando interfaz I2C por software (SoftI2C).
    Proporciona funciones para inicializar la pantalla, mostrar textos centrados,
    mensajes predefinidos y datos en forma de lista, así como apagar la pantalla.
    """

    def __init__(self):
        """
        Inicializa la conexión I2C con la pantalla OLED en los pines GPIO 4 (SDA) y 5 (SCL).
        Verifica que la pantalla esté presente en la dirección 0x3C.
        En caso de error, imprime un mensaje y deja la pantalla como None.
        """
        try:
            self.i2c = SoftI2C(sda=Pin(4), scl=Pin(5), freq=100000)
            time.sleep(1)
            devices = self.i2c.scan()
            if 0x3c not in devices:
                raise OSError("OLED no detectada en dirección 0x3C")
            self.oled = ssd1306.SSD1306_I2C(128, 64, self.i2c, addr=0x3c)
        except Exception as e:
            print(f"Error al inicializar OLED: {e}")
            self.oled = None

    def clear(self):
        """
        Limpia la pantalla OLED llenándola de píxeles apagados y actualiza la pantalla.
        """
        if self.oled:
            self.oled.fill(0)
            self.oled.show()

    def mostrar_texto_centrado(self, texto, y):
        """
        Muestra un texto centrado horizontalmente en la posición vertical `y`.

        :param texto: Cadena de texto a mostrar (máximo 16 caracteres).
        :param y: Coordenada vertical (en píxeles) para mostrar el texto.
        """
        if self.oled:
            max_chars = 16
            texto = texto[:max_chars]
            x = (128 - len(texto) * 8) // 2  # Cada carácter ocupa 8 píxeles ancho
            self.oled.text(texto, x, y)

    def iniciando(self):
        """
        Muestra el mensaje de inicio del sistema en la pantalla OLED.
        """
        if self.oled:
            self.clear()
            self.mostrar_texto_centrado("Iniciando", 24)
            self.mostrar_texto_centrado("sistema...", 34)
            self.oled.show()

    def tomar_data(self):
        """
        Muestra el mensaje "Tomando datos..." en la pantalla OLED.
        Si la pantalla no está lista, imprime mensaje en consola.
        """
        if self.oled:
            self.clear()
            self.mostrar_texto_centrado("Tomando datos...", 24)
            self.oled.show()
        else:
            print("No listo aun")

    def conect_espNow(self):
        """
        Muestra el mensaje de conexión con ESP-NOW en la pantalla OLED.
        """
        if self.oled:
            self.clear()
            self.mostrar_texto_centrado("Conectando con", 20)
            self.mostrar_texto_centrado("ESP-NOW", 30)
            self.oled.show()

    def mostrar_datos(self, lista_datos):
        """
        Muestra una lista de líneas de texto en la pantalla OLED, una línea debajo de otra.

        :param lista_datos: Lista de cadenas de texto a mostrar.
        """
        if self.oled:
            self.clear()
            y = 0
            for linea in lista_datos:
                self.oled.text(linea, 0, y)
                y += 10  # Separación vertical entre líneas
            self.oled.show()
            
    def apagar(self):
        """
        Apaga la pantalla OLED utilizando el comando de poweroff del controlador SSD1306,
        limpia el buffer y actualiza la pantalla para reflejarlo.
        """
        if self.oled:
            self.oled.poweroff()
            self.oled.fill(0)
            self.oled.show()