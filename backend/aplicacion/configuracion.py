from functools import lru_cache
from urllib.parse import urlparse

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ESQUEMAS_URL_PERMITIDOS = ("http", "https")
ESQUEMAS_BD_PERMITIDOS = ("postgres", "postgresql", "postgresql+psycopg", "postgresql+psycopg2")
ESQUEMAS_BD_SIN_DRIVER = ("postgres", "postgresql")


def validar_url_http_segura(valor: str, nombre_campo: str) -> str:
    if not valor:
        return valor
    analizada = urlparse(valor)
    if analizada.scheme not in ESQUEMAS_URL_PERMITIDOS:
        raise ValueError(f"{nombre_campo} debe utilizar protocolo http o https.")
    if analizada.username or analizada.password:
        raise ValueError(f"{nombre_campo} no debe incluir credenciales embebidas.")
    if not analizada.netloc:
        raise ValueError(f"{nombre_campo} debe incluir un host valido.")
    return valor.rstrip("/")


class ConfiguracionAplicacion(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    nombre_aplicacion: str = Field(default="TraxCopilot API", alias="NOMBRE_APLICACION")
    version_aplicacion: str = Field(default="1.0.0-mvp-trl5", alias="VERSION_APLICACION")
    entorno_aplicacion: str = Field(default="desarrollo", alias="ENTORNO_APLICACION")
    host_servidor: str = Field(default="0.0.0.0", alias="HOST_SERVIDOR")
    puerto_servidor: int = Field(default=8000, ge=1, le=65535, alias="PUERTO_SERVIDOR")
    origenes_cors: str = Field(alias="ORIGENES_CORS")

    url_base_datos: str = Field(alias="URL_BASE_DATOS")

    secreto_jwt: str = Field(min_length=32, alias="SECRETO_JWT")
    algoritmo_jwt: str = Field(default="HS256", alias="ALGORITMO_JWT")
    expiracion_jwt_minutos: int = Field(default=480, ge=5, le=10080, alias="EXPIRACION_JWT_MINUTOS")
    habilitar_auth_demo: bool = Field(default=True, alias="HABILITAR_AUTH_DEMO")

    proveedor_llm: str = Field(default="hibrido", alias="PROVEEDOR_LLM")
    clave_api_openai: str = Field(default="", alias="CLAVE_API_OPENAI")
    modelo_openai: str = Field(default="gpt-4o-mini", alias="MODELO_OPENAI")
    url_base_openai: str = Field(default="https://api.openai.com/v1", alias="URL_BASE_OPENAI")
    clave_api_gemini: str = Field(default="", alias="CLAVE_API_GEMINI")
    modelo_gemini: str = Field(default="gemini-2.0-flash", alias="MODELO_GEMINI")
    url_base_gemini: str = Field(
        default="https://generativelanguage.googleapis.com/v1beta",
        alias="URL_BASE_GEMINI",
    )
    tiempo_espera_llm_segundos: float = Field(
        default=20.0,
        ge=1.0,
        le=120.0,
        alias="TIEMPO_ESPERA_LLM_SEGUNDOS",
    )

    url_motor_osrm: str = Field(
        default="https://router.project-osrm.org",
        alias="URL_MOTOR_OSRM",
    )
    clave_api_google_routes: str = Field(default="", alias="CLAVE_API_GOOGLE_ROUTES")
    url_google_routes: str = Field(
        default="https://routes.googleapis.com/directions/v2:computeRoutes",
        alias="URL_GOOGLE_ROUTES",
    )
    tiempo_espera_cartografia_segundos: float = Field(
        default=8.0,
        ge=1.0,
        le=60.0,
        alias="TIEMPO_ESPERA_CARTOGRAFIA_SEGUNDOS",
    )

    costo_total_km_mxn: float = Field(default=16.7, gt=0.0, alias="COSTO_TOTAL_KM_MXN")
    rendimiento_diesel_km_litro: float = Field(
        default=4.10,
        gt=0.0,
        alias="RENDIMIENTO_DIESEL_KM_LITRO",
    )
    precio_diesel_litro_mxn: float = Field(default=25.5, gt=0.0, alias="PRECIO_DIESEL_LITRO_MXN")
    factor_emision_diesel_kg_co2e_litro: float = Field(
        default=2.68,
        gt=0.0,
        alias="FACTOR_EMISION_DIESEL_KG_CO2E_LITRO",
    )
    benchmark_carbono_gco2e_pax_km: float = Field(
        default=18.72,
        gt=0.0,
        alias="BENCHMARK_CARBONO_GCO2E_PAX_KM",
    )
    dias_operativos_mes: int = Field(default=22, ge=1, le=31, alias="DIAS_OPERATIVOS_MES")
    dias_operativos_anio: int = Field(default=264, ge=1, le=366, alias="DIAS_OPERATIVOS_ANIO")
    tiempo_limite_solver_segundos: int = Field(
        default=10,
        ge=1,
        le=60,
        alias="TIEMPO_LIMITE_SOLVER_SEGUNDOS",
    )
    velocidad_urbana_base_kmh: float = Field(
        default=26.0,
        gt=5.0,
        le=100.0,
        alias="VELOCIDAD_URBANA_BASE_KMH",
    )
    factor_trafico_hora_pico: float = Field(
        default=1.28,
        ge=1.0,
        le=3.0,
        alias="FACTOR_TRAFICO_HORA_PICO",
    )
    factor_tortuosidad_vial: float = Field(
        default=1.28,
        ge=1.0,
        le=2.5,
        alias="FACTOR_TORTUOSIDAD_VIAL",
    )

    @field_validator("url_base_datos")
    @classmethod
    def validar_url_base_datos(cls, valor: str) -> str:
        analizada = urlparse(valor)
        if analizada.scheme not in ESQUEMAS_BD_PERMITIDOS:
            raise ValueError("URL_BASE_DATOS debe apuntar a PostgreSQL/PostGIS.")
        if analizada.scheme in ESQUEMAS_BD_SIN_DRIVER:
            # Los proveedores gestionados entregan postgres:// o postgresql://; se fuerza psycopg 3.
            return valor.replace(f"{analizada.scheme}://", "postgresql+psycopg://", 1)
        return valor

    @field_validator("url_base_openai")
    @classmethod
    def validar_url_openai(cls, valor: str) -> str:
        return validar_url_http_segura(valor, "URL_BASE_OPENAI")

    @field_validator("url_base_gemini")
    @classmethod
    def validar_url_gemini(cls, valor: str) -> str:
        return validar_url_http_segura(valor, "URL_BASE_GEMINI")

    @field_validator("url_motor_osrm")
    @classmethod
    def validar_url_osrm(cls, valor: str) -> str:
        return validar_url_http_segura(valor, "URL_MOTOR_OSRM")

    @field_validator("url_google_routes")
    @classmethod
    def validar_url_google_routes(cls, valor: str) -> str:
        return validar_url_http_segura(valor, "URL_GOOGLE_ROUTES")

    @property
    def lista_origenes_cors(self) -> list[str]:
        return [origen.strip() for origen in self.origenes_cors.split(",") if origen.strip()]


@lru_cache(maxsize=1)
def obtener_configuracion() -> ConfiguracionAplicacion:
    return ConfiguracionAplicacion()
