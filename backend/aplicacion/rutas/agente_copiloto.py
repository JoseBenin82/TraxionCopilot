from threading import Lock
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from aplicacion.adaptadores.geocodificacion import (
    AdaptadorGeocodificacion,
    obtener_configuracion_geocodificacion,
)
from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.esquemas.agente_copiloto import RespuestaChatAgente, SolicitudChatAgente
from aplicacion.seguridad.autenticacion import UsuarioAutenticado, VerificadorRol
from aplicacion.seguridad.privacidad import DetectorPrivacidadArco
from aplicacion.servicios.agente_copiloto.capa_respuesta import obtener_interprete_entrenado
from aplicacion.servicios.agente_copiloto.resolucion_registros import ServicioResolucionRegistros
from aplicacion.servicios.agente_copiloto.servicio_agente import ServicioAgenteCopiloto
from aplicacion.servicios.agente_copiloto.sesion_agente import AlmacenSesionesAgente

enrutador_agente_copiloto = APIRouter(tags=["Agente Copiloto conversacional (AG-01 a AG-08)"])

ROLES_AGENTE = VerificadorRol(
    (
        RolUsuario.PLANEADOR,
        RolUsuario.SUPERVISOR,
        RolUsuario.ADMIN_TAAS,
    ),
)

_candado_construccion = Lock()


def construir_servicio_agente(
    contenedor: ContenedorServicios,
    geocodificador: AdaptadorGeocodificacion,
) -> ServicioAgenteCopiloto:
    almacen_sesiones = AlmacenSesionesAgente()
    resolucion = ServicioResolucionRegistros(
        repositorio=contenedor.repositorio,
        detector_privacidad=DetectorPrivacidadArco(),
        servicio_gobernanza=contenedor.servicio_gobernanza,
        geocodificador=geocodificador,
        almacen_sesiones=almacen_sesiones,
    )
    return ServicioAgenteCopiloto(
        repositorio=contenedor.repositorio,
        servicio_plantillas=contenedor.servicio_plantillas,
        resolucion=resolucion,
        almacen_sesiones=almacen_sesiones,
        interprete=obtener_interprete_entrenado(),
    )


def obtener_servicio_agente(solicitud: Request) -> ServicioAgenteCopiloto:
    estado_aplicacion = solicitud.app.state
    with _candado_construccion:
        servicio = getattr(estado_aplicacion, "servicio_agente_copiloto", None)
        if servicio is None:
            servicio = construir_servicio_agente(
                obtener_contenedor(solicitud),
                AdaptadorGeocodificacion(obtener_configuracion_geocodificacion()),
            )
            estado_aplicacion.servicio_agente_copiloto = servicio
    return servicio


@enrutador_agente_copiloto.post(
    "/scenarios/{scenario_id}/agent/chat",
    response_model=RespuestaChatAgente,
    response_model_by_alias=True,
    summary="Conversar con el Agente Copiloto: revisa datos faltantes antes de optimizar",
)
def conversar_con_agente(
    scenario_id: UUID,
    solicitud: SolicitudChatAgente,
    usuario: UsuarioAutenticado = Depends(ROLES_AGENTE),
    servicio: ServicioAgenteCopiloto = Depends(obtener_servicio_agente),
) -> RespuestaChatAgente:
    return servicio.conversar(scenario_id, solicitud, usuario)
