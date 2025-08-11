from Dominio.App import App
from Dominio.controladorCentral import ControladorCentral
import asyncio, machine
async def main():
    controlador = ControladorCentral()
    app = App(controlador)
    
    # Tareas en segundo plano
    asyncio.create_task(controlador.timer.count3min())
    asyncio.create_task(controlador.timer.countEncendido())
    
    # Bucle principal
    await app.ciclo_principal()  # Se ejecuta hasta que estadoEncendido=False

if __name__ == "__main__":
    asyncio.run(main())
    
# Main, se declaran los objetos necsarios, tareas secuendarias no bloqueantes y la ejecucución del ciclo principal
