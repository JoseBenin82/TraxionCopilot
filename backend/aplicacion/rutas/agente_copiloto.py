from dataclasses import dataclass
from threading import Lock
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from aplicacion.adaptadores.geocodificacion import (
    AdaptadorGeocodificacion,
    obtener_configuracion_geocodificacion,
)
from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.esquemas.agente_copiloto import (
    RespuestaCasoTraxion,
    RespuestaChatAgente,
    SolicitudChatAgente,
)
from aplicacion.seguridad.autenticacion import UsuarioAutenticado, VerificadorRol
from aplicacion.seguridad.privacidad import DetectorPrivacidadArco
from aplicacion.servicios.agente_copiloto.capa_respuesta import obtener_interprete_entrenado
from aplicacion.servicios.agente_copiloto.resolucion_registros import ServicioResolucionRegistros
from aplicacion.servicios.agente_copiloto.revision_optimizacion import (
    ServicioRevisionOptimizacion,
)
from aplicacion.servicios.agente_copiloto.servicio_agente import ServicioAgenteCopiloto
from aplicacion.servicios.agente_copiloto.servicio_caso_traxion import ServicioCasoTraxion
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


@dataclass(frozen=True)
class ComponentesAgente:
    agente: ServicioAgenteCopiloto
    caso_traxion: ServicioCasoTraxion


def construir_componentes_agente(
    contenedor: ContenedorServicios,
    geocodificador: AdaptadorGeocodificacion,
) -> ComponentesAgente:
    almacen_sesiones = AlmacenSesionesAgente()
    resolucion = ServicioResolucionRegistros(
        repositorio=contenedor.repositorio,
        detector_privacidad=DetectorPrivacidadArco(),
        servicio_gobernanza=contenedor.servicio_gobernanza,
        geocodificador=geocodificador,
        almacen_sesiones=almacen_sesiones,
    )
    revision = ServicioRevisionOptimizacion(
        repositorio=contenedor.repositorio,
        servicio_plantillas=contenedor.servicio_plantillas,
        servicio_optimizacion=contenedor.servicio_optimizacion,
        almacen_sesiones=almacen_sesiones,
    )
    agente = ServicioAgenteCopiloto(
        repositorio=contenedor.repositorio,
        servicio_plantillas=contenedor.servicio_plantillas,
        resolucion=resolucion,
        revision=revision,
        almacen_sesiones=almacen_sesiones,
        interprete=obtener_interprete_entrenado(),
        servicio_impacto=contenedor.servicio_impacto_exportacion,
    )
    caso_traxion = ServicioCasoTraxion(
        servicio_escenarios=contenedor.servicio_escenarios,
        agente=agente,
        resolucion=resolucion,
        revision=revision,
    )
    return ComponentesAgente(agente=agente, caso_traxion=caso_traxion)


def obtener_componentes_agente(solicitud: Request) -> ComponentesAgente:
    estado_aplicacion = solicitud.app.state
    with _candado_construccion:
        componentes = getattr(estado_aplicacion, "componentes_agente_copiloto", None)
        if componentes is None:
            componentes = construir_componentes_agente(
                obtener_contenedor(solicitud),
                AdaptadorGeocodificacion(obtener_configuracion_geocodificacion()),
            )
            estado_aplicacion.componentes_agente_copiloto = componentes
    return componentes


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
    componentes: ComponentesAgente = Depends(obtener_componentes_agente),
) -> RespuestaChatAgente:
    return componentes.agente.conversar(scenario_id, solicitud, usuario)


@enrutador_agente_copiloto.post(
    "/demo/caso-traxion",
    response_model=RespuestaCasoTraxion,
    response_model_by_alias=True,
    summary="Ejecutar el Caso Traxion del kickoff y responder las 4 preguntas del jurado",
)
def ejecutar_caso_traxion(
    usuario: UsuarioAutenticado = Depends(ROLES_AGENTE),
    componentes: ComponentesAgente = Depends(obtener_componentes_agente),
) -> RespuestaCasoTraxion:
    return componentes.caso_traxion.ejecutar(usuario)
