from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, PlainTextResponse, Response

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.esquemas.impacto_exportacion import (
    RespuestaPublicarTaas,
    SolicitudPublicarTaas,
    TableroImpacto,
)
from aplicacion.seguridad.autenticacion import (
    UsuarioAutenticado,
    VerificadorRol,
    obtener_usuario_actual,
)

enrutador_impacto_exportacion = APIRouter(tags=["Impacto Financiero y ASG (CU-07)"])

ROLES_PUBLICACION_TAAS = VerificadorRol(
    (
        RolUsuario.SUPERVISOR,
        RolUsuario.ADMIN_TAAS,
        RolUsuario.SISTEMA_EXTERNO,
    ),
)


@enrutador_impacto_exportacion.get(
    "/scenarios/{scenario_id}/impact-dashboard",
    response_model=TableroImpacto,
    response_model_by_alias=True,
    summary="Obtener Tablero de Impacto Financiero, Operativo, Personas y ASG",
)
def obtener_tablero_impacto(
    scenario_id: UUID,
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> TableroImpacto:
    return contenedor.servicio_impacto_exportacion.obtener_tablero_impacto(scenario_id)


@enrutador_impacto_exportacion.get(
    "/scenarios/{scenario_id}/impact-report",
    response_model=None,
    summary="Exportar reporte ejecutivo auditable para licitacion comercial y ASG",
)
def exportar_reporte_impacto(
    scenario_id: UUID,
    formato: Literal["json", "csv"] = Query(default="json", alias="format"),
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> Response:
    if formato == "csv":
        contenido_csv = contenedor.servicio_impacto_exportacion.generar_csv_reporte_impacto(
            scenario_id,
        )
        return PlainTextResponse(
            content=contenido_csv,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="reporte_impacto_{scenario_id}.csv"',
            },
        )
    tablero = contenedor.servicio_impacto_exportacion.obtener_tablero_impacto(scenario_id)
    return JSONResponse(content=tablero.model_dump(mode="json", by_alias=True))


@enrutador_impacto_exportacion.get(
    "/scenarios/{scenario_id}/export/manifest",
    response_model=None,
    tags=["Exportacion TaaS (CU-08)"],
    summary="Exportar Manifiesto de Paradas y Horarios (Gate 5)",
)
def exportar_manifiesto(
    scenario_id: UUID,
    formato: Literal["json", "csv"] = Query(default="json", alias="format"),
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> Response:
    if formato == "csv":
        contenido_csv = contenedor.servicio_impacto_exportacion.exportar_manifiesto_csv(
            scenario_id,
        )
        return PlainTextResponse(
            content=contenido_csv,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="manifiesto_{scenario_id}.csv"',
            },
        )
    manifiesto = contenedor.servicio_impacto_exportacion.exportar_manifiesto_json(scenario_id)
    return JSONResponse(content=manifiesto.model_dump(mode="json", by_alias=True))


@enrutador_impacto_exportacion.get(
    "/scenarios/{scenario_id}/export/geojson",
    tags=["Exportacion TaaS (CU-08)"],
    summary="Exportar Trazos de Ruta y Geocercas de Parada en formato GeoJSON (Gate 5)",
)
def exportar_geojson(
    scenario_id: UUID,
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> JSONResponse:
    coleccion = contenedor.servicio_impacto_exportacion.exportar_geojson(scenario_id)
    return JSONResponse(
        content=coleccion.model_dump(mode="json", by_alias=True),
        media_type="application/geo+json",
    )


@enrutador_impacto_exportacion.get(
    "/scenarios/{scenario_id}/export/fleet-summary",
    response_model=None,
    tags=["Exportacion TaaS (CU-08)"],
    summary="Exportar Resumen de Asignacion de Flota por Patio (Gate 5)",
)
def exportar_resumen_flota(
    scenario_id: UUID,
    formato: Literal["json", "csv"] = Query(default="json", alias="format"),
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> Response:
    if formato == "csv":
        contenido_csv = contenedor.servicio_impacto_exportacion.exportar_resumen_flota_csv(
            scenario_id,
        )
        return PlainTextResponse(
            content=contenido_csv,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="flota_{scenario_id}.csv"',
            },
        )
    resumen = contenedor.servicio_impacto_exportacion.exportar_resumen_flota_json(scenario_id)
    return JSONResponse(content=resumen.model_dump(mode="json", by_alias=True))


@enrutador_impacto_exportacion.post(
    "/scenarios/{scenario_id}/publish-taas",
    response_model=RespuestaPublicarTaas,
    response_model_by_alias=True,
    tags=["Exportacion TaaS (CU-08)"],
    summary="Publicar escenario aprobado hacia el ecosistema operativo TRAXION (Gate 5)",
)
def publicar_taas(
    scenario_id: UUID,
    solicitud: SolicitudPublicarTaas,
    usuario: UsuarioAutenticado = Depends(ROLES_PUBLICACION_TAAS),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaPublicarTaas:
    return contenedor.servicio_impacto_exportacion.publicar_en_taas(
        escenario_id=scenario_id,
        solicitud=solicitud,
        usuario=usuario,
    )
