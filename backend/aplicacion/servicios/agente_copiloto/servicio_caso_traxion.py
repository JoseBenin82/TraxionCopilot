from collections import Counter
from uuid import UUID

from aplicacion.esquemas.agente_copiloto import (
    AccionAgente,
    AlertaRegla,
    DatoServicio,
    EstadoAgente,
    PreguntaAgente,
    RespuestaCasoTraxion,
    RespuestaChatAgente,
    ResumenRutaCaso,
    SolicitudChatAgente,
    TipoAccionAgente,
)
from aplicacion.esquemas.escenarios import EscenarioRespuesta, SolicitudCrearEscenario
from aplicacion.esquemas.optimizacion import PlanRuta
from aplicacion.esquemas.plantillas import ReglasBlandas
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.servicios.agente_copiloto.caso_traxion_chalco import (
    NOMBRE_ARCHIVO_PADRON,
    PLANTILLA_CASO,
    construir_escenario,
    generar_padron_csv_texto,
)
from aplicacion.servicios.agente_copiloto.evaluacion_reglas import (
    calcular_semaforo,
    evaluar_alertas_ruta,
)
from aplicacion.servicios.agente_copiloto.redaccion_mensajes import (
    opciones_para_registro,
    redactar_pregunta_registro,
)
from aplicacion.servicios.agente_copiloto.resolucion_registros import ServicioResolucionRegistros
from aplicacion.servicios.agente_copiloto.revision_optimizacion import (
    ServicioRevisionOptimizacion,
)
from aplicacion.servicios.agente_copiloto.servicio_agente import (
    SEPARADOR_MENSAJES,
    ServicioAgenteCopiloto,
)
from aplicacion.servicios.servicio_privacidad_demanda import ServicioEscenariosDemanda

# DEBT-AG-05: la demo responde con valores fijos del planeador; la prioridad elegida coincide
# con el modo MINIMIZAR_COSTO_KM de TPL-IND-01 porque el motor aun no recibe la prioridad.
RESPUESTAS_DEMO: dict[DatoServicio, str] = {
    DatoServicio.PLANTILLA: PLANTILLA_CASO,
    DatoServicio.PRIORIDAD: "Menos costo",
}


def _resumir_ruta(ruta: PlanRuta, reglas: ReglasBlandas) -> ResumenRutaCaso:
    return ResumenRutaCaso(
        ruta_id=ruta.ruta_id,
        tipo_vehiculo=ruta.tipo_vehiculo.value,
        capacidad_vehiculo=ruta.capacidad_vehiculo,
        pasajeros_asignados=ruta.pasajeros_asignados,
        ocupacion_pct=ruta.ocupacion_pct,
        total_paradas=len(ruta.paradas),
        tiempo_maximo_a_bordo_minutos=ruta.tiempo_maximo_pasajero_a_bordo_minutos,
        semaforo=calcular_semaforo(evaluar_alertas_ruta(ruta, reglas)),
    )


def _ultima_pregunta(respuesta: RespuestaChatAgente) -> str:
    return respuesta.mensaje_asistente.split(SEPARADOR_MENSAJES)[-1]


def redactar_resumen_caso(respuesta: RespuestaCasoTraxion) -> str:
    unidades = ", ".join(
        f"{cantidad} {tipo}" for tipo, cantidad in respuesta.unidades_por_tipo.items()
    )
    preguntas_registro = sum(1 for p in respuesta.preguntas_agente if p.numero_fila is not None)
    return (
        f"De {respuesta.total_colaboradores} colaboradores, {respuesta.pasajeros_optimizados} "
        f"tienen ubicación válida y se optimizaron. Unidades: {respuesta.total_unidades} "
        f"({unidades}). Paradas: {respuesta.total_paradas}. Tiempo máximo a bordo: "
        f"{respuesta.tiempo_maximo_a_bordo_minutos} min (límite de la plantilla: "
        f"{respuesta.limite_a_bordo_plantilla_minutos} min). El agente hizo "
        f"{len(respuesta.preguntas_agente)} preguntas, {preguntas_registro} de ellas por "
        "registros sin dirección exacta, en lugar de inventar su ubicación."
    )


class ServicioCasoTraxion:
    def __init__(
        self,
        servicio_escenarios: ServicioEscenariosDemanda,
        agente: ServicioAgenteCopiloto,
        resolucion: ServicioResolucionRegistros,
        revision: ServicioRevisionOptimizacion,
    ) -> None:
        self._servicio_escenarios = servicio_escenarios
        self._agente = agente
        self._resolucion = resolucion
        self._revision = revision

    def ejecutar(self, usuario: UsuarioAutenticado) -> RespuestaCasoTraxion:
        escenario = self._servicio_escenarios.crear_escenario(
            SolicitudCrearEscenario.model_validate(construir_escenario()),
            usuario,
        )
        ingesta = self._servicio_escenarios.ingestar_demanda_archivo(
            escenario.escenario_id,
            NOMBRE_ARCHIVO_PADRON,
            generar_padron_csv_texto().encode("utf-8"),
            True,
            usuario,
        )
        preguntas = self._responder_preguntas_servicio(escenario.escenario_id, usuario)
        escenario = self._servicio_escenarios.obtener_escenario(escenario.escenario_id)
        preguntas.extend(self._preguntas_por_registro(escenario))
        self._revision.optimizar(escenario, usuario)
        escenario = self._servicio_escenarios.obtener_escenario(escenario.escenario_id)
        return self._construir_respuesta(escenario, ingesta.total_filas_recibidas, preguntas)

    def _responder_preguntas_servicio(
        self,
        escenario_id: UUID,
        usuario: UsuarioAutenticado,
    ) -> list[PreguntaAgente]:
        preguntas: list[PreguntaAgente] = []
        respuesta = self._agente.conversar(escenario_id, SolicitudChatAgente(), usuario)
        for _ in RESPUESTAS_DEMO:
            dato = respuesta.dato_faltante
            if respuesta.estado_agente != EstadoAgente.FALTA_DATO_SERVICIO or dato is None:
                break
            preguntas.append(
                PreguntaAgente(
                    dato_servicio=dato,
                    pregunta=_ultima_pregunta(respuesta),
                    opciones=respuesta.opciones,
                ),
            )
            accion = AccionAgente(
                tipo=TipoAccionAgente.RESPONDER_DATO_SERVICIO,
                valor=RESPUESTAS_DEMO.get(dato, ""),
            )
            respuesta = self._agente.conversar(
                escenario_id, SolicitudChatAgente(accion=accion), usuario
            )
        return preguntas

    def _preguntas_por_registro(self, escenario: EscenarioRespuesta) -> list[PreguntaAgente]:
        return [
            PreguntaAgente(
                numero_fila=pendiente.numero_fila,
                pregunta=(
                    f"Fila {pendiente.numero_fila}: {pendiente.motivo.rstrip('.')}. "
                    f"{redactar_pregunta_registro(pendiente)}"
                ),
                opciones=opciones_para_registro(pendiente),
            )
            for pendiente in self._resolucion.listar_pendientes(escenario)
        ]

    def _alertas(self, escenario: EscenarioRespuesta, rutas: list[PlanRuta]) -> list[AlertaRegla]:
        alerta_infactible = self._revision.alerta_infactibilidad(escenario)
        if alerta_infactible is not None:
            return [alerta_infactible]
        return self._revision.evaluar_alertas(escenario, rutas)

    def _construir_respuesta(
        self,
        escenario: EscenarioRespuesta,
        total_colaboradores: int,
        preguntas: list[PreguntaAgente],
    ) -> RespuestaCasoTraxion:
        rutas = self._revision.rutas_vigentes(escenario)
        reglas = self._revision.reglas_efectivas(escenario)
        alertas = self._alertas(escenario, rutas)
        tiempos = [ruta.tiempo_maximo_pasajero_a_bordo_minutos for ruta in rutas]
        respuesta = RespuestaCasoTraxion(
            escenario_id=escenario.escenario_id,
            total_colaboradores=total_colaboradores,
            pasajeros_optimizados=sum(ruta.pasajeros_asignados for ruta in rutas),
            total_unidades=len(rutas),
            unidades_por_tipo=dict(Counter(ruta.tipo_vehiculo.value for ruta in rutas)),
            total_paradas=sum(len(ruta.paradas) for ruta in rutas),
            tiempo_maximo_a_bordo_minutos=max(tiempos, default=None),
            limite_a_bordo_plantilla_minutos=reglas.tiempo_maximo_a_bordo_minutos,
            preguntas_agente=preguntas,
            rutas=[_resumir_ruta(ruta, reglas) for ruta in rutas],
            alertas_reglas=alertas,
            semaforo=calcular_semaforo(alertas),
            resumen="",
        )
        return respuesta.model_copy(update={"resumen": redactar_resumen_caso(respuesta)})
