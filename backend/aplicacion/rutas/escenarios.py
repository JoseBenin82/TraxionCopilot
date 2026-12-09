from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import PlainTextResponse

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import EstadoEscenario, RolUsuario
from aplicacion.esquemas.escenarios import (
    EscenarioRespuesta,
    ListaEscenariosRespuesta,
    RespuestaIngestaDemanda,
    SolicitudCrearEscenario,
)
from aplicacion.seguridad.autenticacion import (
    UsuarioAutenticado,
    VerificadorRol,
    obtener_usuario_actual,
)

enrutador_escenarios = APIRouter(tags=["Escenarios y Demanda (CU-01)"])

ROLES_EDICION_ESCENARIO = VerificadorRol(
    (
        RolUsuario.PLANEADOR,
        RolUsuario.SUPERVISOR,
        RolUsuario.ADMIN_TAAS,
        RolUsuario.FUNDACION_TRAXION,
    ),
)


@enrutador_escenarios.get(
    "/scenarios",
    response_model=ListaEscenariosRespuesta,
    response_model_by_alias=True,
    summary="Listar escenarios de planeacion",
)
def listar_escenarios(
    estado: EstadoEscenario | None = Query(default=None, alias="status"),
    region: str | None = Query(default=None, alias="region"),
    limite: int = Query(default=20, ge=1, le=100, alias="limit"),
    desplazamiento: int = Query(default=0, ge=0, alias="offset"),
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> ListaEscenariosRespuesta:
    return contenedor.servicio_escenarios.listar_escenarios(
        estado=estado,
        region=region,
        limite=limite,
        desplazamiento=desplazamiento,
    )


@enrutador_escenarios.post(
    "/scenarios",
    response_model=EscenarioRespuesta,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un nuevo escenario de planeacion",
)
def crear_escenario(
    solicitud: SolicitudCrearEscenario,
    usuario: UsuarioAutenticado = Depends(ROLES_EDICION_ESCENARIO),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> EscenarioRespuesta:
    return contenedor.servicio_escenarios.crear_escenario(solicitud, usuario)


@enrutador_escenarios.get(
    "/scenarios/{scenario_id}",
    response_model=EscenarioRespuesta,
    response_model_by_alias=True,
    summary="Obtener detalle completo de un escenario",
)
def obtener_escenario(
    scenario_id: UUID,
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> EscenarioRespuesta:
    return contenedor.servicio_escenarios.obtener_escenario(scenario_id)


@enrutador_escenarios.post(
    "/scenarios/{scenario_id}/demand",
    response_model=RespuestaIngestaDemanda,
    response_model_by_alias=True,
    summary="Cargar y anonimizar padron de demanda (Gate 1 — Privacidad ARCO)",
)
async def cargar_demanda(
    scenario_id: UUID,
    file: UploadFile = File(...),
    snap_to_road_node: bool = Form(default=True),
    usuario: UsuarioAutenticado = Depends(ROLES_EDICION_ESCENARIO),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaIngestaDemanda:
    contenido = await file.read()
    return contenedor.servicio_escenarios.ingestar_demanda_archivo(
        escenario_id=scenario_id,
        nombre_archivo=file.filename or "demanda.csv",
        contenido=contenido,
        proyectar_nodo_vial=snap_to_road_node,
        usuario=usuario,
    )


@enrutador_escenarios.get(
    "/scenarios/{scenario_id}/demand/errors",
    response_class=PlainTextResponse,
    summary="Descargar reporte de filas invalidas de demanda (Excepcion E1)",
)
def descargar_errores_demanda(
    scenario_id: UUID,
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> PlainTextResponse:
    contenido_csv = contenedor.servicio_escenarios.generar_csv_errores_demanda(scenario_id)
    return PlainTextResponse(
        content=contenido_csv,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="errores_demanda_{scenario_id}.csv"',
        },
    )
