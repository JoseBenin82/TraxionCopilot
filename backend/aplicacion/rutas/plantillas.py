from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import RolUsuario, TipoPerfilPlantilla
from aplicacion.esquemas.plantillas import (
    ExcepcionPlantilla,
    PlantillaEstandar,
    RespuestaAsignarPlantilla,
    SolicitudAprobarExcepcion,
    SolicitudAsignarPlantilla,
    SolicitudCrearPlantilla,
)
from aplicacion.seguridad.autenticacion import (
    UsuarioAutenticado,
    VerificadorRol,
    obtener_usuario_actual,
)

enrutador_plantillas = APIRouter(tags=["Plantillas de Estandares (CU-02)"])

SOLO_ADMIN_TAAS = VerificadorRol((RolUsuario.ADMIN_TAAS,))
ROLES_ASIGNAR_PLANTILLA = VerificadorRol(
    (
        RolUsuario.PLANEADOR,
        RolUsuario.SUPERVISOR,
        RolUsuario.ADMIN_TAAS,
        RolUsuario.FUNDACION_TRAXION,
    ),
)
ROLES_SUPERVISOR = VerificadorRol((RolUsuario.SUPERVISOR, RolUsuario.ADMIN_TAAS))


@enrutador_plantillas.get(
    "/templates",
    response_model=list[PlantillaEstandar],
    response_model_by_alias=True,
    summary="Listar plantillas corporativas de estandares",
)
def listar_plantillas(
    tipo_perfil: TipoPerfilPlantilla | None = Query(default=None, alias="profile_type"),
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> list[PlantillaEstandar]:
    return contenedor.servicio_plantillas.listar_plantillas(tipo_perfil=tipo_perfil)


@enrutador_plantillas.post(
    "/templates",
    response_model=PlantillaEstandar,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Crear o versionar plantilla corporativa maestra (Admin TaaS)",
)
def crear_plantilla(
    solicitud: SolicitudCrearPlantilla,
    usuario: UsuarioAutenticado = Depends(SOLO_ADMIN_TAAS),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> PlantillaEstandar:
    return contenedor.servicio_plantillas.crear_plantilla(solicitud, usuario)


@enrutador_plantillas.get(
    "/templates/{template_id}",
    response_model=PlantillaEstandar,
    response_model_by_alias=True,
    summary="Obtener detalle de plantilla estandar (Reglas Duras y Blandas)",
)
def obtener_plantilla(
    template_id: str,
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> PlantillaEstandar:
    return contenedor.servicio_plantillas.obtener_plantilla(template_id)


@enrutador_plantillas.put(
    "/scenarios/{scenario_id}/template",
    response_model=RespuestaAsignarPlantilla,
    response_model_by_alias=True,
    summary="Asignar plantilla de estandares al escenario y parametrizar reglas blandas",
)
def asignar_plantilla_escenario(
    scenario_id: UUID,
    solicitud: SolicitudAsignarPlantilla,
    usuario: UsuarioAutenticado = Depends(ROLES_ASIGNAR_PLANTILLA),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaAsignarPlantilla:
    return contenedor.servicio_plantillas.asignar_plantilla_a_escenario(
        escenario_id=scenario_id,
        solicitud=solicitud,
        usuario=usuario,
    )


@enrutador_plantillas.post(
    "/scenarios/{scenario_id}/template/exceptions/{exception_id}/approve",
    response_model=ExcepcionPlantilla,
    response_model_by_alias=True,
    summary="Autorizar excepcion controlada de regla blanda (Supervisor de Operaciones)",
)
def aprobar_excepcion_plantilla(
    scenario_id: UUID,
    exception_id: str,
    solicitud: SolicitudAprobarExcepcion,
    usuario: UsuarioAutenticado = Depends(ROLES_SUPERVISOR),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> ExcepcionPlantilla:
    return contenedor.servicio_plantillas.aprobar_excepcion(
        escenario_id=scenario_id,
        excepcion_id=exception_id,
        solicitud=solicitud,
        usuario=usuario,
    )
