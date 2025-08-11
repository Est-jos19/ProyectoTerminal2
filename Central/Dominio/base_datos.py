#!/usr/bin/python
# -*- coding: utf-8 -*-
import os
import machine
import ujson
from machine import SDCard  # Importar la clase SDCard para manejo de la tarjeta SD

class BD:
    
    #Clase para gestionar almacenamiento de datos en una tarjeta SD.
    #Permite montar la tarjeta, validar archivos, agregar y leer datos en formato JSON,
    #así como particionar datos para transmisión en bloques.
    

    def __init__(self):
        
        # Inicializa la clase configurando la tarjeta SD y montándola en el sistema de archivos.
        # Define la ruta del archivo de datos y valida su existencia o creación.
        
        try:
            # Configuración del bus SPI para la tarjeta SD (ajustar pines según hardware)
            sd = machine.SDCard(slot=2, sck=14, mosi=15, miso=2, cs=13)
            os.mount(sd, "/sd")
            print("Tarjeta SD montada correctamente en /sd")
        except Exception as e:
            print("Error al montar la tarjeta SD:", e)

        self.ruta_archivo = "/sd/data_Qx2.json"
        self.validar_existencia()

    def validar_existencia(self):
        
        # Verifica la existencia del directorio montado y del archivo de datos.
        # Si el archivo no existe, lo crea vacío para almacenamiento posterior.
        
        try:
            if "sd" not in os.listdir("/"):
                print("Directorio /sd no encontrado. Verifique que la tarjeta SD esté montada correctamente.")
                return

            if "data_Qx2.json" not in os.listdir("/sd"):
                print("Archivo de datos no encontrado, creando archivo vacío...")
                with open(self.ruta_archivo, "w") as f:
                    ujson.dump([], f)
            else:
                print("Archivo de datos encontrado.")
        except Exception as e:
            print("Error al validar existencia del archivo:", e)

    def agregar_dato_json(self, nuevo_dato_json):
    
        # Agrega un nuevo registro JSON al archivo de datos existente.

        # Parámetros:
        #   nuevo_dato_json (str o dict): Nuevo dato en formato JSON como cadena o diccionario.

        # Excepciones:
        #    ValueError: Si el dato en formato cadena no es un JSON válido.
        
        if isinstance(nuevo_dato_json, str):
            try:
                nuevo_dato = ujson.loads(nuevo_dato_json)
            except ValueError:
                raise ValueError("El dato proporcionado no es un JSON válido.")
        else:
            nuevo_dato = nuevo_dato_json

        self.validar_existencia()

        try:
            with open(self.ruta_archivo, "r") as f:
                contenido = f.read()
                datos_existentes = ujson.loads(contenido) if contenido.strip() else []
        except Exception as e:
            print("Error al leer archivo existente:", e)
            datos_existentes = []

        datos_existentes.append(nuevo_dato)

        temp_path = self.ruta_archivo + ".tmp"
        try:
            with open(temp_path, "w") as f:
                ujson.dump(datos_existentes, f)
            os.rename(temp_path, self.ruta_archivo)
        except Exception as e:
            try:
                os.remove(temp_path)
            except:
                pass
            raise e

    def leer_datos(self):
        # Lee y retorna la lista completa de datos almacenados en el archivo JSON.

        #Retorna:
        #    list: Lista con los datos almacenados. Retorna lista vacía si ocurre un error.
        
        try:
            with open(self.ruta_archivo, "r") as f:
                return ujson.load(f)
        except Exception as e:
            print("Error leyendo archivo de datos:", e)
            return []

    def particionar_datos(self):
        
        # Divide el contenido del archivo de datos en fragmentos de tamaño adecuado para transmisión.
        # Retorna:
        #    list: Lista de diccionarios, cada uno representando una parte con su índice, total y datos.
        
        MAX_CHUNK_SIZE = 1024  # Tamaño máximo permitido por el protocolo de transmisión

        self.validar_existencia()

        try:
            with open(self.ruta_archivo, "r") as f:
                contenido = f.read()
        except Exception as e:
            print("Error leyendo archivo para particionar:", e)
            return []

        total_len = len(contenido)
        partes = [contenido[i:i + MAX_CHUNK_SIZE] for i in range(0, total_len, MAX_CHUNK_SIZE)]
        total_partes = len(partes)

        mensajes = []
        for i, parte in enumerate(partes):
            mensaje = {
                "parte": i + 1,
                "total": total_partes,
                "data": parte
            }
            mensajes.append(mensaje)

        return mensajes