from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from aplicacion.configuracion import ConfiguracionAplicacion, obtener_configuracion
from aplicacion.dependencias import construir_contenedor
from aplicacion.errores import ErrorDominio, ErrorInfactibilidad
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.rutas.agente_copiloto import enrutador_agente_copiloto
from aplicacion.rutas.auditoria import enrutador_auditoria
from aplicacion.rutas.autenticacion import enrutador_autenticacion
from aplicacion.rutas.copiloto_ia import enrutador_copiloto_ia
from aplicacion.rutas.escenarios import enrutador_escenarios
from aplicacion.rutas.gobernanza import enrutador_gobernanza
from aplicacion.rutas.impacto_exportacion import enrutador_impacto_exportacion
from aplicacion.rutas.optimizacion import enrutador_optimizacion
from aplicacion.rutas.plantillas import enrutador_plantillas
from aplicacion.rutas.sistema import enrutador_sistema

PREFIJO_API_V1 = "/api/v1"


@asynccontextmanager
async def ciclo_vida_aplicacion(aplicacion: FastAPI) -> AsyncIterator[None]:
    contenedor = aplicacion.state.contenedor
    contenedor.repositorio.inicializar_esquema_y_semillas()
    yield


def manejar_error_infactibilidad(
    _solicitud: Request,
    error: ErrorInfactibilidad,
) -> JSONResponse:
    return JSONResponse(
        status_code=error.estado_http,
        content={
            "code": error.codigo,
            "message": error.mensaje,
            "root_cause_constraint": error.restriccion_causante,
            "suggested_actions": error.acciones_sugeridas,
        },
    )


def manejar_error_dominio(
    _solicitud: Request,
    error: ErrorDominio,
) -> JSONResponse:
    return JSONResponse(
        status_code=error.estado_http,
        content={
            "code": error.codigo,
            "message": error.mensaje,
            "details": error.detalles,
        },
    )


def manejar_error_validacion_pydantic(
    _solicitud: Request,
    error: RequestValidationError,
) -> JSONResponse:
    errores_limpios = [
        {"campo": ".".join(str(p) for p in item.get("loc", [])), "mensaje": item.get("msg", "")}
        for item in error.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "code": "ERROR_VALIDACION_ESQUEMA",
            "message": "Los datos enviados no cumplen el contrato esperado por la API.",
            "details": {"errores": errores_limpios},
        },
    )


def manejar_error_inesperado(_solicitud: Request, _error: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "code": "ERROR_INTERNO_SERVIDOR",
            "message": "Ocurrio un error interno al procesar la solicitud.",
            "details": None,
        },
    )


def crear_aplicacion(
    configuracion_inyectada: ConfiguracionAplicacion | None = None,
    repositorio_inyectado: RepositorioTraxCopilot | None = None,
) -> FastAPI:
    configuracion = configuracion_inyectada or obtener_configuracion()
    aplicacion = FastAPI(
        title=configuracion.nombre_aplicacion,
        version=configuracion.version_aplicacion,
        description=(
            "API REST TaaS para TraxCopilot (MVP TRL 5) — Estandarizador Inteligente de Rutas "
            "de Movilidad de Personas (LIPU by TRAXION)."
        ),
        lifespan=ciclo_vida_aplicacion,
    )
    aplicacion.state.contenedor = construir_contenedor(
        configuracion=configuracion,
        repositorio_inyectado=repositorio_inyectado,
    )
    aplicacion.add_middleware(
        CORSMiddleware,
        allow_origins=configuracion.lista_origenes_cors,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    aplicacion.add_exception_handler(ErrorInfactibilidad, manejar_error_infactibilidad)
    aplicacion.add_exception_handler(ErrorDominio, manejar_error_dominio)
    aplicacion.add_exception_handler(RequestValidationError, manejar_error_validacion_pydantic)
    aplicacion.add_exception_handler(Exception, manejar_error_inesperado)
    for enrutador in (
        enrutador_sistema,
        enrutador_autenticacion,
        enrutador_escenarios,
        enrutador_plantillas,
        enrutador_auditoria,
        enrutador_copiloto_ia,
        enrutador_optimizacion,
        enrutador_impacto_exportacion,
        enrutador_gobernanza,
        enrutador_agente_copiloto,
    ):
        aplicacion.include_router(enrutador, prefix=PREFIJO_API_V1)
    return aplicacion
