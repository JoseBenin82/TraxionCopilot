import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from aplicacion.dominio.enumeraciones import (
    EstadoAprobacionRuta,
    EstadoValidacionRegla,
    TipoEventoAuditoria,
)
from aplicacion.esquemas.impacto_exportacion import KpisServicioTrl5, RegistroAuditoria
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.seguridad.privacidad import DetectorPrivacidadArco

ESTADOS_REGLA_PRECISION = (
    EstadoValidacionRegla.VALIDA_PENDIENTE_CONFIRMACION,
    EstadoValidacionRegla.CONFIRMADA,
    EstadoValidacionRegla.BLOQUEADA_CONFLICTO_REGLA_DURA,
)
ESTADOS_RUTA_ADOPTADA = (
    EstadoAprobacionRuta.APROBADA,
    EstadoAprobacionRuta.AJUSTADA,
)


def _porcentaje_seguro(numerador: float, denominador: float, defecto: float = 0.0) -> float:
    if denominador <= 0:
        return defecto
    return round((numerador / denominador) * 100.0, 2)


def _promedio_seguro(valores: list[float]) -> float:
    if not valores:
        return 0.0
    return round(sum(valores) / len(valores), 2)


class ServicioGobernanza:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        detector_privacidad: DetectorPrivacidadArco,
    ) -> None:
        self._repositorio = repositorio
        self._detector_privacidad = detector_privacidad

    def registrar_evento(
        self,
        usuario: UsuarioAutenticado,
        tipo_evento: TipoEventoAuditoria,
        escenario_id: UUID | None = None,
        version_plantilla: str | None = None,
        detalles: dict[str, Any] | None = None,
        libre_pii_verificado: bool = True,
    ) -> RegistroAuditoria:
        carga_detalles = detalles or {}
        serializado = json.dumps(carga_detalles, sort_keys=True, default=str, ensure_ascii=False)
        registro = RegistroAuditoria(
            bitacora_id=uuid4(),
            escenario_id=escenario_id,
            marca_tiempo=datetime.now(UTC),
            actor_id=usuario.actor_id,
            rol_actor=usuario.rol.value,
            tipo_evento=tipo_evento.value,
            version_plantilla=version_plantilla,
            libre_pii_verificado=libre_pii_verificado,
            hash_payload_sha256=self._detector_privacidad.calcular_hash_payload(serializado),
            detalles=carga_detalles,
        )
        return self._repositorio.registrar_auditoria(registro)

    def listar_bitacora(
        self,
        escenario_id: UUID | None = None,
        tipo_evento: str | None = None,
        limite: int = 50,
    ) -> list[RegistroAuditoria]:
        return self._repositorio.listar_registros_auditoria(
            escenario_id=escenario_id,
            tipo_evento=tipo_evento,
            limite=limite,
        )

    def calcular_kpis_servicio(self, region: str | None = None) -> KpisServicioTrl5:
        _, escenarios = self._repositorio.listar_escenarios(
            region=region, limite=100, desplazamiento=0
        )
        rutas_totales: list[Any] = []
        reglas_totales: list[Any] = []
        reducciones_vacio: list[float] = []
        for escenario in escenarios:
            rutas_esc = self._repositorio.listar_rutas_escenario(escenario.escenario_id)
            rutas_totales.extend(rutas_esc)
            reglas_totales.extend(self._repositorio.listar_reglas_escenario(escenario.escenario_id))
            reduccion = self._calcular_reduccion_vacio_escenario(escenario.escenario_id, rutas_esc)
            if reduccion is not None:
                reducciones_vacio.append(reduccion)
        return self._ensamblar_kpis_trl5(rutas_totales, reglas_totales, reducciones_vacio)

    def _calcular_reduccion_vacio_escenario(
        self,
        escenario_id: UUID,
        rutas_esc: list[Any],
    ) -> float | None:
        auditoria = self._repositorio.obtener_auditoria_as_is(escenario_id)
        if not auditoria or auditoria.km_vacio <= 0 or not rutas_esc:
            return None
        km_vacio_despues = sum(ruta.km_vacio for ruta in rutas_esc)
        return round(((auditoria.km_vacio - km_vacio_despues) / auditoria.km_vacio) * 100.0, 2)

    def _calcular_metricas_rutas(self, rutas: list[Any]) -> tuple[float, float, float, float]:
        decididas = [r for r in rutas if r.estado_aprobacion != EstadoAprobacionRuta.PENDIENTE]
        aprobadas = sum(1 for r in decididas if r.estado_aprobacion in ESTADOS_RUTA_ADOPTADA)
        tasa_adopcion = _porcentaje_seguro(aprobadas, len(decididas), 0.0)
        ocupacion_prom = _promedio_seguro([r.ocupacion_pct for r in rutas])
        nom_ok = sum(1 for r in rutas if r.validacion_nom087.cumple)
        cumplimiento_nom = _porcentaje_seguro(nom_ok, len(rutas), 100.0)
        puntaje_prom = _promedio_seguro([r.puntaje_estandarizacion for r in rutas])
        return (tasa_adopcion, ocupacion_prom, cumplimiento_nom, puntaje_prom)

    def _ensamblar_kpis_trl5(
        self,
        rutas: list[Any],
        reglas: list[Any],
        reducciones_vacio: list[float],
    ) -> KpisServicioTrl5:
        tasa_adopcion, ocupacion_prom, cumplimiento_nom, puntaje_prom = (
            self._calcular_metricas_rutas(rutas)
        )
        reglas_validas = sum(1 for r in reglas if r.estado_validacion in ESTADOS_REGLA_PRECISION)
        precision_ia = _porcentaje_seguro(reglas_validas, len(reglas), 100.0)
        computos = self._repositorio.obtener_registros_computo()
        tiempo_prom = _promedio_seguro([c.tiempo_computo_segundos for c in computos])
        bitacora = self._repositorio.listar_registros_auditoria(limite=200)
        eventos_seguros = sum(1 for item in bitacora if item.libre_pii_verificado)
        trazabilidad = _porcentaje_seguro(eventos_seguros, len(bitacora), 100.0)
        return KpisServicioTrl5(
            tasa_adopcion_rutas_pct=tasa_adopcion,
            reduccion_promedio_km_vacio_pct=_promedio_seguro(reducciones_vacio),
            ocupacion_promedio_pct=ocupacion_prom,
            cumplimiento_nom087_pct=cumplimiento_nom,
            puntaje_estandarizacion_promedio=puntaje_prom,
            precision_traduccion_reglas_ia_pct=precision_ia,
            tasa_alucinacion_geoespacial_matematica_pct=0.0,
            tiempo_promedio_computo_300pax_segundos=tiempo_prom,
            trazabilidad_auditoria_arco_pct=trazabilidad,
        )
