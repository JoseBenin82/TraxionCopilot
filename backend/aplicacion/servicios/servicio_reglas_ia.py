from uuid import UUID, uuid4

from aplicacion.adaptadores.copiloto_llm import AdaptadorCopilotoLlm, BorradorReglaIa
from aplicacion.dominio.enumeraciones import (
    EstadoRespuestaParseo,
    EstadoValidacionRegla,
    TipoEventoAuditoria,
)
from aplicacion.errores import ErrorConflicto, ErrorNoEncontrado, ErrorValidacionEntrada
from aplicacion.esquemas.reglas_ia import (
    DetalleConflictoRegla,
    ReglaParseada,
    RespuestaParsearReglas,
    SolicitudParsearReglas,
)
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.seguridad.privacidad import DetectorPrivacidadArco
from aplicacion.servicios.servicio_gobernanza import ServicioGobernanza


class ServicioReglasIa:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        adaptador_llm: AdaptadorCopilotoLlm,
        detector_privacidad: DetectorPrivacidadArco,
        servicio_gobernanza: ServicioGobernanza,
    ) -> None:
        self._repositorio = repositorio
        self._adaptador_llm = adaptador_llm
        self._detector_privacidad = detector_privacidad
        self._servicio_gobernanza = servicio_gobernanza

    def parsear_reglas_lenguaje_natural(
        self,
        solicitud: SolicitudParsearReglas,
        usuario: UsuarioAutenticado,
    ) -> RespuestaParsearReglas:
        escenario = self._repositorio.obtener_escenario(solicitud.escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {solicitud.escenario_id}.")
        pii_detectada = self._detector_privacidad.detectar_pii_en_texto(
            solicitud.instruccion_lenguaje_natural,
        )
        if pii_detectada:
            raise ErrorValidacionEntrada(
                mensaje=(
                    "Se detectaron datos personales identificables (PII) en la instruccion. "
                    "Elimina correos, telefonos, CURP o RFC antes de enviarla al Copiloto IA."
                ),
                codigo="PII_DETECTADA_EN_INSTRUCCION",
                estado_http=422,
                detalles={"tipos_pii": pii_detectada},
            )
        turnos_escenario = [turno.turno_id for turno in escenario.turnos]
        resultado_llm = self._adaptador_llm.traducir_regla(
            solicitud.instruccion_lenguaje_natural,
            turnos_escenario,
        )
        respuesta = self._construir_respuesta_parseo(
            escenario_id=solicitud.escenario_id,
            version_plantilla=escenario.version_plantilla,
            resultado_llm=resultado_llm,
            usuario=usuario,
        )
        if respuesta.reglas_propuestas:
            self._repositorio.agregar_reglas_escenario(
                solicitud.escenario_id,
                respuesta.reglas_propuestas,
            )
        return respuesta

    def listar_reglas_escenario(self, escenario_id: UUID) -> list[ReglaParseada]:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        return self._repositorio.listar_reglas_escenario(escenario_id)

    def confirmar_regla(
        self,
        escenario_id: UUID,
        regla_id: str,
        usuario: UsuarioAutenticado,
    ) -> ReglaParseada:
        reglas = self.listar_reglas_escenario(escenario_id)
        objetivo = next((item for item in reglas if item.regla_id == regla_id), None)
        if objetivo is None:
            raise ErrorNoEncontrado(f"No se encontro la regla {regla_id} en el escenario.")
        if objetivo.estado_validacion == EstadoValidacionRegla.BLOQUEADA_CONFLICTO_REGLA_DURA:
            raise ErrorConflicto(
                "No se puede confirmar una regla bloqueada por conflicto con Regla Dura.",
                codigo="REGLA_BLOQUEADA_NOM087",
            )
        confirmada = objetivo.model_copy(
            update={
                "estado_validacion": EstadoValidacionRegla.CONFIRMADA,
                "confirmada_por_humano": True,
            },
        )
        self._repositorio.actualizar_regla_escenario(escenario_id, confirmada)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.REGLA_PARSEADA_IA,
            escenario_id=escenario_id,
            detalles={"accion": "REGLA_CONFIRMADA", "regla_id": regla_id},
        )
        return confirmada

    def _construir_respuesta_parseo(
        self,
        escenario_id: UUID,
        version_plantilla: str | None,
        resultado_llm: object,
        usuario: UsuarioAutenticado,
    ) -> RespuestaParsearReglas:
        if resultado_llm.conflicto_detectado is not None:
            regla_dura, explicacion, sugerencia = resultado_llm.conflicto_detectado
            self._registrar_evento_parseo(
                usuario,
                escenario_id,
                version_plantilla,
                EstadoRespuestaParseo.CONFLICTO_REGLA_DURA,
                0,
            )
            return RespuestaParsearReglas(
                escenario_id=escenario_id,
                estado=EstadoRespuestaParseo.CONFLICTO_REGLA_DURA,
                libre_de_pii=True,
                politica_cero_retencion_aplicada=True,
                reglas_propuestas=[],
                pregunta_aclaracion=None,
                detalle_conflicto=DetalleConflictoRegla(
                    regla_dura_infringida=regla_dura,
                    explicacion=explicacion,
                    ajuste_valido_sugerido=sugerencia,
                ),
            )
        if resultado_llm.pregunta_aclaracion and not resultado_llm.reglas_borrador:
            self._registrar_evento_parseo(
                usuario,
                escenario_id,
                version_plantilla,
                EstadoRespuestaParseo.AMBIGUA_REQUIERE_ACLARACION,
                0,
            )
            return RespuestaParsearReglas(
                escenario_id=escenario_id,
                estado=EstadoRespuestaParseo.AMBIGUA_REQUIERE_ACLARACION,
                libre_de_pii=True,
                politica_cero_retencion_aplicada=True,
                reglas_propuestas=[],
                pregunta_aclaracion=resultado_llm.pregunta_aclaracion,
                detalle_conflicto=None,
            )
        reglas = [self._convertir_borrador(item) for item in resultado_llm.reglas_borrador]
        self._registrar_evento_parseo(
            usuario,
            escenario_id,
            version_plantilla,
            EstadoRespuestaParseo.VALIDA,
            len(reglas),
        )
        return RespuestaParsearReglas(
            escenario_id=escenario_id,
            estado=EstadoRespuestaParseo.VALIDA,
            libre_de_pii=True,
            politica_cero_retencion_aplicada=True,
            reglas_propuestas=reglas,
            pregunta_aclaracion=None,
            detalle_conflicto=None,
        )

    def _convertir_borrador(self, borrador: BorradorReglaIa) -> ReglaParseada:
        return ReglaParseada(
            regla_id=f"RULE-AI-{str(uuid4())[:6].upper()}",
            tipo_regla=borrador.tipo_regla,
            turnos_objetivo=borrador.turnos_objetivo,
            parametros=borrador.parametros,
            resumen_legible=borrador.resumen_legible,
            puntaje_confianza=round(borrador.puntaje_confianza, 2),
            estado_validacion=EstadoValidacionRegla.VALIDA_PENDIENTE_CONFIRMACION,
            confirmada_por_humano=False,
        )

    def _registrar_evento_parseo(
        self,
        usuario: UsuarioAutenticado,
        escenario_id: UUID,
        version_plantilla: str | None,
        estado: EstadoRespuestaParseo,
        cantidad_reglas: int,
    ) -> None:
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.REGLA_PARSEADA_IA,
            escenario_id=escenario_id,
            version_plantilla=version_plantilla,
            detalles={"estado": estado.value, "reglas_propuestas": cantidad_reglas},
            libre_pii_verificado=True,
        )
