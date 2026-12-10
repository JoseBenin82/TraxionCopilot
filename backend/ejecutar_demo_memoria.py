"""Arranca la API con el repositorio en memoria (sin PostgreSQL) para demos locales.

Uso:  python ejecutar_demo_memoria.py
Los datos se pierden al detener el servidor. Para operar con PostGIS usa:
uvicorn aplicacion.principal:crear_aplicacion --factory
"""

import uvicorn
from aplicacion.principal import crear_aplicacion
from aplicacion.repositorios.repositorio_memoria import RepositorioMemoria

HOST_DEMO = "127.0.0.1"
PUERTO_DEMO = 8000


def construir_aplicacion_demo():
    return crear_aplicacion(repositorio_inyectado=RepositorioMemoria())


if __name__ == "__main__":
    uvicorn.run(construir_aplicacion_demo(), host=HOST_DEMO, port=PUERTO_DEMO)
