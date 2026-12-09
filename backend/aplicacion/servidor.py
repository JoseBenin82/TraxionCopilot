import uvicorn

from aplicacion.configuracion import obtener_configuracion
from aplicacion.principal import crear_aplicacion

aplicacion = crear_aplicacion()


def ejecutar_servidor() -> None:
    configuracion = obtener_configuracion()
    uvicorn.run(
        "aplicacion.servidor:aplicacion",
        host=configuracion.host_servidor,
        port=configuracion.puerto_servidor,
        reload=configuracion.entorno_aplicacion == "desarrollo",
    )


if __name__ == "__main__":
    ejecutar_servidor()
