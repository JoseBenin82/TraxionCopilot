import logging
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache

import httpx
from pydantic import BaseModel, Field, TypeAdapter, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from aplicacion.configuracion import validar_url_http_segura
from aplicacion.servicios.agente_copiloto.capa_procesamiento import normalizar_texto
from aplicacion.servicios.agente_copiloto.catalogo_colonias import (
    ColoniaConocida,
    buscar_colonia,
    encontrar_colonia_en_texto,
)

CODIGO_PAIS_BUSQUEDA = "mx"
IDIOMA_RESULTADOS = "es"
RUTA_BUSQUEDA_NOMINATIM = "/search"

registro = logging.getLogger(__name__)


class FiltroDireccionesEnRegistros(logging.Filter):
    def filter(self, registro_log: logging.LogRecord) -> bool:
        return f"{RUTA_BUSQUEDA_NOMINATIM}?" not in registro_log.getMessage()


logging.getLogger("httpx").addFilter(FiltroDireccionesEnRegistros())


class ConfiguracionGeocodificacion(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    url_nominatim: str = Field(
        default="https://nominatim.openstreetmap.org",
        alias="URL_NOMINATIM",
    )
    agente_usuario_http: str = Field(
        default="TraxCopilot-Hackathon/1.0",
        min_length=3,
        alias="USER_AGENT_GEOCODIFICACION",
    )
    tiempo_espera_segundos: float = Field(
        default=5.0,
        ge=1.0,
        le=30.0,
        alias="TIEMPO_ESPERA_GEOCODIFICACION_SEGUNDOS",
    )

    @field_validator("url_nominatim")
    @classmethod
    def validar_url_nominatim(cls, valor: str) -> str:
        return validar_url_http_segura(valor, "URL_NOMINATIM")


@lru_cache(maxsize=1)
def obtener_configuracion_geocodificacion() -> ConfiguracionGeocodificacion:
    return ConfiguracionGeocodificacion()


class FuenteGeocodificacion(StrEnum):
    NOMINATIM = "NOMINATIM"
    CATALOGO_COLONIAS = "CATALOGO_COLONIAS"


@dataclass(frozen=True)
class CoordenadaGeocodificada:
    latitud: float
    longitud: float
    es_aproximada: bool
    fuente: FuenteGeocodificacion


class _LugarNominatim(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)


_LECTOR_RESPUESTA_NOMINATIM = TypeAdapter(list[_LugarNominatim])


def _coordenada_de_colonia(colonia: ColoniaConocida | None) -> CoordenadaGeocodificada | None:
    if colonia is None:
        return None
    return CoordenadaGeocodificada(
        latitud=colonia.latitud,
        longitud=colonia.longitud,
        es_aproximada=True,
        fuente=FuenteGeocodificacion.CATALOGO_COLONIAS,
    )


class AdaptadorGeocodificacion:
    def __init__(
        self,
        configuracion: ConfiguracionGeocodificacion,
        transporte: httpx.BaseTransport | None = None,
    ) -> None:
        self._configuracion = configuracion
        self._transporte = transporte

    def geocodificar_direccion(self, direccion: str) -> CoordenadaGeocodificada | None:
        exacta = self._consultar_nominatim(direccion)
        if exacta is not None:
            return exacta
        return _coordenada_de_colonia(encontrar_colonia_en_texto(normalizar_texto(direccion)))

    def ubicar_colonia(self, nombre_colonia: str) -> CoordenadaGeocodificada | None:
        return _coordenada_de_colonia(buscar_colonia(nombre_colonia))

    def _consultar_nominatim(self, direccion: str) -> CoordenadaGeocodificada | None:
        try:
            with httpx.Client(
                timeout=self._configuracion.tiempo_espera_segundos,
                transport=self._transporte,
            ) as cliente:
                respuesta = cliente.get(
                    f"{self._configuracion.url_nominatim}{RUTA_BUSQUEDA_NOMINATIM}",
                    params={
                        "q": direccion,
                        "format": "jsonv2",
                        "limit": 1,
                        "countrycodes": CODIGO_PAIS_BUSQUEDA,
                    },
                    headers={
                        "User-Agent": self._configuracion.agente_usuario_http,
                        "Accept-Language": IDIOMA_RESULTADOS,
                    },
                )
                respuesta.raise_for_status()
                lugares = _LECTOR_RESPUESTA_NOMINATIM.validate_json(respuesta.content)
        except (httpx.HTTPError, ValidationError) as error:
            registro.warning("Geocodificacion externa no disponible: %s", type(error).__name__)
            return None
        if not lugares:
            return None
        return CoordenadaGeocodificada(
            latitud=lugares[0].lat,
            longitud=lugares[0].lon,
            es_aproximada=False,
            fuente=FuenteGeocodificacion.NOMINATIM,
        )
