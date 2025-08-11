#!/usr/bin/python
# -*- coding: utf-8 -*-

from machine import UART
import uasyncio as asyncio
import network
import aioespnow, asyncio
from ubinascii import unhexlify
import time, ujson

class EspNow:
    """
    Clase para manejar comunicación ESP-NOW en dispositivos ESP32 con MicroPython.
    Permite inicializar ESP-NOW, registrar peers, enviar mensajes, recibir mensajes y enviar datos fragmentados.
    """
    def __init__(self, inicio):
        """
        Inicializa la clase EspNow.
        :param inicio: Booleano para activar o desactivar ESP-NOW
        """
        # Lista de MACs conocidas (peers autorizados)
        self.macs = [ b'\xa0\xddl\xb2\xb4t']
        
        # Diccionario alias -> MAC address de peers
        self.Peers_AD = {
            "Central": b'\xa0\xddl\xb2\xb4t',
        }
        
        self.alias = list(self.Peers_AD.keys())  # Lista de alias conocidos
        self.Inicializado = False                # Flag para estado de inicialización
        self.e = None                           # Objeto ESP-NOW (aioespnow.AIOESPNow)
        self.inicio = inicio                    # Configuración inicial pasada al constructor
        self.confirmado = False                 # Flag para confirmación de envío

    def iniciarespNow(self):
        """
        Inicializa o desactiva el módulo ESP-NOW basado en el valor de self.inicio.
        """
        if self.inicio:
            network.WLAN(network.STA_IF).active(True)  # Activa WiFi en modo station para ESP-NOW
            self.e = aioespnow.AIOESPNow()             # Crea instancia de ESP-NOW asíncrono
            self.e.active(True)                         # Activa ESP-NOW
            self.Inicializado = True
            print("ESP-NOW inicializado.")
        else:
            network.WLAN(network.STA_IF).active(False)  # Desactiva WiFi
            self.e = aioespnow.AIOESPNow()
            self.e.active(False)                         # Desactiva ESP-NOW
            self.Inicializado = False

    def registrarPeers(self):
        """
        Registra todos los peers en la lista self.Peers_AD en el ESP-NOW.
        Es necesario para poder enviar datos a esos dispositivos.
        """
        if not self.Inicializado:
            print("ESP-NOW no está inicializado.")
            return

        for nombre in self.alias:
            mac = self.Peers_AD[nombre]
            try:
                self.e.add_peer(mac)  # Añade peer
                print(f"Peer registrado: {nombre} ({self.Peers_AD[nombre]})")
            except OSError as err:
                # Error si el peer ya estaba registrado
                if err.args[0] == -12395:  # Código ESP_ERR_ESPNOW_EXIST
                    print(f"Peer ya estaba registrado: {nombre}")
                else:
                    raise

    async def enviar(self, alias, mensaje, sync=True):
        """
        Envía un mensaje al peer identificado por alias.
        :param alias: Alias del peer a quien enviar
        :param mensaje: Mensaje en bytes para enviar
        :param sync: Si True espera confirmación (no implementado completamente)
        """
        if alias not in self.Peers_AD:
            print("Alias no registrado.")
            return

        print("Enviando mensaje...")
        # Envía mensaje y espera confirmación de envío (asíncrono)
        self.confirmacion = await self.e.asend(self.Peers_AD["Central"], mensaje)

        # Verifica si se confirmó recepción (flag confirmado no se actualiza aquí)
        if self.confirmado:
            print("Confirmación recibida: mensaje entregado.")
            return
        else:
            print("No se ha recibido confirmación.")

    async def sendACK(self):
        """
        Envía un mensaje de ACK (confirmación) al peer central.
        """
        await self.e.asend(self.Peers_AD["Central"], b'ACK1')

    async def escuchar(self):
        """
        Coroutine que escucha mensajes entrantes de peers.
        Procesa ACKs y valida que la MAC esté registrada.
        """
        if not self.Inicializado:
            return

        while True:
            mac, msg = await self.e.arecv()  # Espera mensaje entrante
            print(f"Mensaje recibido de: {mac} → {msg}")

            if mac in self.macs:
                if msg == b"ACK":
                    self.confirmado = True
                    print("ACK recibido correctamente.")
                    print("ACK1 enviado")
                    await self.sendACK()  # Envía confirmación de vuelta
                
            else:
                print(f"Dispositivo no reconocido: {mac}")

            self.msg = msg  # Guarda último mensaje recibido

    async def enviar_fragmentado(self, alias, datos):
        """
        Envía datos grandes fragmentándolos en partes pequeñas para ESP-NOW.
        :param alias: Alias del peer destino
        :param datos: Diccionario con los datos a enviar
        :return: True si envío exitoso, False en caso de error
        """
        if alias not in self.Peers_AD:
            print("Alias no registrado.")
            return False

        try:
            # Convierte el diccionario a JSON y luego a bytes
            byte_data = ujson.dumps(datos).encode('utf-8')

            # Tamaño máximo por fragmento (ajustable)
            chunk_size = 200

            # Divide los datos en fragmentos
            chunks = [byte_data[i:i+chunk_size] for i in range(0, len(byte_data), chunk_size)]

            print(f"Número de fragmentos a enviar: {len(chunks)}")

            # Envía cada fragmento precedido por un índice (1 byte)
            for i, chunk in enumerate(chunks):
                packet = i.to_bytes(1, 'big') + chunk
                await self.e.asend(self.Peers_AD[alias], packet)

            return True

        except Exception as e:
            print(f"Error enviando fragmentos: {e}")
            return False