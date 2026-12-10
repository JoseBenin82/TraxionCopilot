import httpx
from aplicacion.adaptadores.geocodificacion import ConfiguracionGeocodificacion

URL_NOMINATIM_PRUEBAS = "http://nominatim.pruebas"
USER_AGENT_PRUEBAS = "TraxCopilot-Pruebas/1.0"
COORDENADA_CHALCO = {"lat": "19.2655", "lon": "-98.8960"}
COORDENADA_MONTERREY = {"lat": "25.6866", "lon": "-100.3161"}


class NominatimSimulado:
    def __init__(self, lugares: list[dict]) -> None:
        self.solicitudes: list[httpx.Request] = []
        self._lugares = lugares

    def __call__(self, solicitud: httpx.Request) -> httpx.Response:
        self.solicitudes.append(solicitud)
        return httpx.Response(200, json=self._lugares)


def configuracion_geocodificacion_pruebas(
    url: str = URL_NOMINATIM_PRUEBAS,
) -> ConfiguracionGeocodificacion:
    return ConfiguracionGeocodificacion(
        URL_NOMINATIM=url,
        USER_AGENT_GEOCODIFICACION=USER_AGENT_PRUEBAS,
        TIEMPO_ESPERA_GEOCODIFICACION_SEGUNDOS=1.0,
    )


def transporte_con_respuesta(lugares: list[dict]) -> httpx.MockTransport:
    return httpx.MockTransport(NominatimSimulado(lugares))


def _lanzar_error_conexion(solicitud: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("sin red", request=solicitud)


def transporte_sin_red() -> httpx.MockTransport:
    return httpx.MockTransport(_lanzar_error_conexion)
