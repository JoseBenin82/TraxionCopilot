import re
from dataclasses import dataclass
from uuid import UUID

from aplicacion.dominio.enumeraciones import TipoPerfilPlantilla
from aplicacion.errores import ErrorDominio, ErrorNoEncontrado, ErrorValidacionEntrada
from aplicacion.esquemas.agente_copiloto import (
    AccionAgente,
    EstadoAgente,
    IntencionPlaneador,
    PrioridadServicio,
    RespuestaChatAgente,
    Semaforo,
    SolicitudChatAgente,
    TipoAccionAgente,
)
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.esquemas.plantillas import PlantillaEstandar, SolicitudAsignarPlantilla
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.servicios.agente_copiloto.capa_datos import MENSAJE_ACLARACION, MENSAJES_BASE
from aplicacion.servicios.agente_copiloto.capa_procesamiento import normalizar_texto
from aplicacion.servicios.agente_copiloto.capa_respuesta import (
    PATRON_CODIGO_PLANTILLA,
    FuenteInterpretacion,
    InterpretacionMensaje,
    InterpreteMensajes,
)
from aplicacion.servicios.agente_copiloto.cuestionario_servicio import (
    construir_contexto_servicio,
    interpretar_prioridad,
)
from aplicacion.servicios.agente_copiloto.estado_agente import (
    ResultadoAgente,
    evaluar_estado_agente,
    puede_optimizar,
)
from aplicacion.servicios.agente_copiloto.evaluacion_reglas import calcular_semaforo
from aplicacion.servicios.agente_copiloto.redaccion_impacto import (
    MENSAJE_SIN_RUTAS_IMPACTO,
    redactar_impacto,
)
from aplicacion.servicios.agente_copiloto.redaccion_mensajes import (
    ResumenDemanda,
    opciones_para,
    redactar_estado,
    redactar_explicacion_rutas,
    respuestas_sugeridas_para,
)
from aplicacion.servicios.agente_copiloto.resolucion_registros import ServicioResolucionRegistros
from aplicacion.servicios.agente_copiloto.revision_optimizacion import (
    ServicioRevisionOptimizacion,
)
from aplicacion.servicios.agente_copiloto.sesion_agente import AlmacenSesionesAgente
from aplicacion.servicios.servicio_impacto_exportacion import ServicioImpactoExportacion
from aplicacion.servicios.servicio_plantillas import ServicioPlantillas

CONFIANZA_ACCION_DIRECTA = 1.0
LONGITUD_MAXIMA_VALOR = 300
SEPARADOR_MENSAJES = "\n\n"
PATRON_REFERENCIA_FILA = re.compile(
    r"\b(?:fila|registro|rengl[oó]n)\s*(?:n[uú]mero\s*)?\d{1,6}\b[\s,:;.-]*",
    re.IGNORECASE,
)
PERFIL_POR_PALABRA: tuple[tuple[str, TipoPerfilPlantilla], ...] = (
    ("industrial", TipoPerfilPlantilla.PLANTA_INDUSTRIAL),
    ("corporativ", TipoPerfilPlantilla.CORPORATIVO),
    ("escolar", TipoPerfilPlantilla.ESCOLAR),
    ("causa", TipoPerfilPlantilla.MOVILIDAD_CON_CAUSA),
)
ETIQUETAS_PRIORIDAD: dict[PrioridadServicio, str] = {
    PrioridadServicio.MENOS_COSTO: "menos costo",
    PrioridadServicio.MENOS_TIEMPO_A_BORDO: "menos tiempo a bordo",
}
INTENCION_POR_ACCION: dict[TipoAccionAgente, IntencionPlaneador] = {
    TipoAccionAgente.RESPONDER_DATO_SERVICIO: IntencionPlaneador.RESPONDER_DATO_SERVICIO,
    TipoAccionAgente.DAR_DIRECCION: IntencionPlaneador.DAR_DIRECCION,
    TipoAccionAgente.USAR_COLONIA: IntencionPlaneador.USAR_COLONIA,
    TipoAccionAgente.EXCLUIR: IntencionPlaneador.EXCLUIR_REGISTRO,
}
ACCION_POR_INTENCION: dict[IntencionPlaneador, TipoAccionAgente] = {
    intencion: accion for accion, intencion in INTENCION_POR_ACCION.items()
}
MENSAJE_FALTAN_DATOS_PARA_OPTIMIZAR = "Antes de optimizar hay que completar lo que falta."
ESTADOS_POST_OPTIMIZACION: frozenset[EstadoAgente] = frozenset(
    {EstadoAgente.REGLA_NO_CUMPLIBLE, EstadoAgente.COMPLETO},
)


@dataclass(frozen=True)
class TurnoConversacion:
    intencion: IntencionPlaneador | None = None
    confianza: float | None = None
    accion: AccionAgente | None = None
    requiere_aclaracion: bool = False


def quitar_referencia_fila(mensaje: str) -> str:
    return PATRON_REFERENCIA_FILA.sub("", mensaje).strip()


def _valor_para_accion(
    tipo: TipoAccionAgente,
    interpretacion: InterpretacionMensaje,
    mensaje: str,
) -> str | None:
    if tipo == TipoAccionAgente.RESPONDER_DATO_SERVICIO:
        return mensaje[:LONGITUD_MAXIMA_VALOR]
    es_direccion_escrita = interpretacion.fuente == FuenteInterpretacion.REGLA
    if tipo == TipoAccionAgente.DAR_DIRECCION and es_direccion_escrita:
        return quitar_referencia_fila(mensaje)[:LONGITUD_MAXIMA_VALOR]
    return None


def accion_desde_interpretacion(
    interpretacion: InterpretacionMensaje,
    mensaje: str,
) -> AccionAgente | None:
    tipo = ACCION_POR_INTENCION.get(interpretacion.intencion)
    if tipo is None:
        return None
    return AccionAgente(
        tipo=tipo,
        numero_fila=interpretacion.numero_fila,
        valor=_valor_para_accion(tipo, interpretacion, mensaje),
    )


class ServicioAgenteCopiloto:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        servicio_plantillas: ServicioPlantillas,
        resolucion: ServicioResolucionRegistros,
        revision: ServicioRevisionOptimizacion,
        almacen_sesiones: AlmacenSesionesAgente,
        interprete: InterpreteMensajes,
        servicio_impacto: ServicioImpactoExportacion,
    ) -> None:
        self._repositorio = repositorio
        self._servicio_plantillas = servicio_plantillas
        self._resolucion = resolucion
        self._revision = revision
        self._almacen_sesiones = almacen_sesiones
        self._interprete = interprete
        self._servicio_impacto = servicio_impacto

    def conversar(
        self,
        escenario_id: UUID,
        solicitud: SolicitudChatAgente,
        usuario: UsuarioAutenticado,
    ) -> RespuestaChatAgente:
        turno = self._interpretar(solicitud)
        mensajes = [
            self._ejecutar_accion(self._obtener_escenario(escenario_id), turno.accion, usuario),
        ]
        mensajes.append(
            self._ejecutar_intencion(self._obtener_escenario(escenario_id), turno, usuario),
        )
        return self._construir_respuesta(self._obtener_escenario(escenario_id), turno, mensajes)

    def _obtener_escenario(self, escenario_id: UUID) -> EscenarioRespuesta:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        return escenario

    def _interpretar(self, solicitud: SolicitudChatAgente) -> TurnoConversacion:
        if solicitud.accion is not None:
            return TurnoConversacion(
                intencion=INTENCION_POR_ACCION[solicitud.accion.tipo],
                confianza=CONFIANZA_ACCION_DIRECTA,
                accion=solicitud.accion,
            )
        mensaje = (solicitud.mensaje or "").strip()
        if not mensaje:
            return TurnoConversacion()
        interpretacion = self._interprete.interpretar(mensaje)
        return TurnoConversacion(
            intencion=interpretacion.intencion,
            confianza=interpretacion.confianza,
            accion=accion_desde_interpretacion(interpretacion, mensaje),
            requiere_aclaracion=interpretacion.requiere_aclaracion,
        )

    def _ejecutar_accion(
        self,
        escenario: EscenarioRespuesta,
        accion: AccionAgente | None,
        usuario: UsuarioAutenticado,
    ) -> str | None:
        if accion is None:
            return None
        if accion.tipo == TipoAccionAgente.RESPONDER_DATO_SERVICIO:
            return self._responder_dato_servicio(escenario, accion.valor or "", usuario)
        pendientes = self._resolucion.listar_pendientes(escenario)
        numero_fila = accion.numero_fila or (pendientes[0].numero_fila if pendientes else None)
        if numero_fila is None:
            return "No hay registros pendientes de ubicación."
        try:
            return self._resolver_registro(escenario, accion, numero_fila, usuario)
        except (ErrorNoEncontrado, ErrorValidacionEntrada) as error:
            return error.mensaje

    def _resolver_registro(
        self,
        escenario: EscenarioRespuesta,
        accion: AccionAgente,
        numero_fila: int,
        usuario: UsuarioAutenticado,
    ) -> str:
        if accion.tipo == TipoAccionAgente.USAR_COLONIA:
            return self._resolucion.usar_colonia(escenario, numero_fila, usuario).mensaje
        if accion.tipo == TipoAccionAgente.EXCLUIR:
            return self._resolucion.excluir(escenario, numero_fila, usuario).mensaje
        if not accion.valor:
            raise ErrorValidacionEntrada(
                f"Escribe la dirección de la fila {numero_fila}: calle, número y colonia.",
            )
        return self._resolucion.dar_direccion(escenario, numero_fila, accion.valor, usuario).mensaje

    def _responder_dato_servicio(
        self,
        escenario: EscenarioRespuesta,
        valor: str,
        usuario: UsuarioAutenticado,
    ) -> str:
        prioridad = interpretar_prioridad(valor)
        if prioridad is not None:
            self._almacen_sesiones.obtener_o_crear(escenario.escenario_id).prioridad = prioridad
            return f"Anotado: la prioridad del servicio es {ETIQUETAS_PRIORIDAD[prioridad]}."
        plantilla_id = self._resolver_plantilla(valor)
        if plantilla_id is None:
            return "No reconocí esa respuesta."
        self._servicio_plantillas.asignar_plantilla_a_escenario(
            escenario.escenario_id,
            SolicitudAsignarPlantilla(plantilla_id=plantilla_id),
            usuario,
        )
        return f"Asigné la plantilla {plantilla_id} al escenario."

    def _resolver_plantilla(self, valor: str) -> str | None:
        codigo = PATRON_CODIGO_PLANTILLA.search(valor)
        if codigo is not None:
            disponibles = {p.plantilla_id.upper(): p.plantilla_id for p in self._plantillas()}
            return disponibles.get(codigo.group(0).upper())
        texto_norm = normalizar_texto(valor)
        perfil = next((p for palabra, p in PERFIL_POR_PALABRA if palabra in texto_norm), None)
        if perfil is None:
            return None
        plantillas = self._servicio_plantillas.listar_plantillas(tipo_perfil=perfil)
        return plantillas[0].plantilla_id if plantillas else None

    def _plantillas(self) -> list[PlantillaEstandar]:
        return self._servicio_plantillas.listar_plantillas()

    def _ejecutar_intencion(
        self,
        escenario: EscenarioRespuesta,
        turno: TurnoConversacion,
        usuario: UsuarioAutenticado,
    ) -> str | None:
        if turno.requiere_aclaracion:
            return MENSAJE_ACLARACION
        if turno.intencion == IntencionPlaneador.CONFIRMAR:
            return self._optimizar_si_esta_listo(escenario, usuario)
        if turno.intencion == IntencionPlaneador.PREGUNTAR_POR_QUE:
            return redactar_explicacion_rutas(self._revision.rutas_vigentes(escenario))
        if turno.intencion == IntencionPlaneador.PREGUNTAR_IMPACTO:
            return self._responder_impacto(escenario)
        return MENSAJES_BASE.get(turno.intencion) if turno.intencion else None

    def _responder_impacto(self, escenario: EscenarioRespuesta) -> str:
        if not self._revision.rutas_vigentes(escenario):
            return MENSAJE_SIN_RUTAS_IMPACTO
        try:
            tablero = self._servicio_impacto.obtener_tablero_impacto(escenario.escenario_id)
        except ErrorDominio as error:
            return error.mensaje
        return redactar_impacto(tablero)

    def _optimizar_si_esta_listo(
        self,
        escenario: EscenarioRespuesta,
        usuario: UsuarioAutenticado,
    ) -> str:
        if not puede_optimizar(self._evaluar_datos(escenario)):
            return MENSAJE_FALTAN_DATOS_PARA_OPTIMIZAR
        return self._revision.optimizar(escenario, usuario)

    def _evaluar_datos(self, escenario: EscenarioRespuesta) -> ResultadoAgente:
        sesion = self._almacen_sesiones.obtener_o_crear(escenario.escenario_id)
        errores = self._repositorio.obtener_errores_demanda(escenario.escenario_id)
        contexto = construir_contexto_servicio(
            escenario,
            sesion.prioridad,
            escenario.total_pasajeros + len(errores),
        )
        return evaluar_estado_agente(contexto, self._resolucion.listar_pendientes(escenario))

    def _evaluar(self, escenario: EscenarioRespuesta) -> ResultadoAgente:
        resultado_datos = self._evaluar_datos(escenario)
        if not puede_optimizar(resultado_datos):
            return resultado_datos
        return self._revision.evaluar(escenario) or resultado_datos

    def _semaforo_si_hay_rutas(self, resultado: ResultadoAgente) -> Semaforo | None:
        if resultado.estado not in ESTADOS_POST_OPTIMIZACION:
            return None
        return calcular_semaforo(resultado.alertas)

    def _construir_respuesta(
        self,
        escenario: EscenarioRespuesta,
        turno: TurnoConversacion,
        mensajes: list[str | None],
    ) -> RespuestaChatAgente:
        sesion = self._almacen_sesiones.obtener_o_crear(escenario.escenario_id)
        resultado = self._evaluar(escenario)
        plantillas = [plantilla.plantilla_id for plantilla in self._plantillas()]
        resumen = ResumenDemanda(
            total_pasajeros=escenario.total_pasajeros,
            total_excluidos=len(sesion.registros_excluidos),
            total_aproximados=len(sesion.banderas_riesgo),
            rutas_desactualizadas=self._revision.hay_rutas_desactualizadas(escenario),
        )
        mensajes.append(redactar_estado(resultado, resumen, plantillas))
        return RespuestaChatAgente(
            estado_agente=resultado.estado,
            mensaje_asistente=SEPARADOR_MENSAJES.join(m for m in mensajes if m),
            dato_faltante=resultado.dato_faltante,
            registros_pendientes=list(resultado.registros_pendientes),
            registros_excluidos=self._resolucion.listar_excluidos(escenario),
            opciones=opciones_para(resultado),
            respuestas_sugeridas=respuestas_sugeridas_para(resultado, plantillas),
            banderas_riesgo=[sesion.banderas_riesgo[f] for f in sorted(sesion.banderas_riesgo)],
            alertas_reglas=list(resultado.alertas),
            semaforo=self._semaforo_si_hay_rutas(resultado),
            listo_para_optimizar=puede_optimizar(resultado),
            intencion=turno.intencion,
            confianza=turno.confianza,
            llm_usado=False,
            pii_enviada_llm=False,
        )
