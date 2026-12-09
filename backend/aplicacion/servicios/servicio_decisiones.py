from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from aplicacion.adaptadores.cartografia import AdaptadorCartografia
from aplicacion.adaptadores.copiloto_llm import AdaptadorCopilotoLlm
from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.dominio.enumeraciones import (
    EstadoAprobacionRuta,
    EstadoEscenario,
    ProveedorCartografia,
    ReglaInfringida,
    SeveridadHallazgo,
    TipoEventoAuditoria,
)
from aplicacion.dominio.geometria import calcular_distancia_haversine_metros
from aplicacion.errores import ErrorConflicto, ErrorNoEncontrado, ErrorValidacionEntrada
from aplicacion.esquemas.auditoria_as_is import HallazgoAuditoria
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.esquemas.optimizacion import (
    ParadaRuta,
    PlanRuta,
    RespuestaAjusteManualParadas,
    RespuestaDecisionRuta,
    SolicitudAjusteManualParadas,
    SolicitudAprobarEscenario,
    SolicitudDecisionRuta,
)
from aplicacion.esquemas.plantillas import ReglasBlandas
from aplicacion.esquemas.reglas_ia import (
    ExplicacionRutaIndividual,
    RespuestaExplicarRutas,
    SolicitudExplicarRutas,
)
from aplicacion.repositorios.interfaz import PasajeroAnonimizado, RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.servicios.servicio_gobernanza import ServicioGobernanza
from aplicacion.servicios.servicio_plantillas import ServicioPlantillas
from aplicacion.servicios.validador_nom087 import ValidadorNom087Lft


class ServicioDecisionesRutas:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        servicio_plantillas: ServicioPlantillas,
        adaptador_cartografia: AdaptadorCartografia,
        adaptador_llm: AdaptadorCopilotoLlm,
        validador_nom087: ValidadorNom087Lft,
        servicio_gobernanza: ServicioGobernanza,
        configuracion: ConfiguracionAplicacion,
    ) -> None:
        self._repositorio = repositorio
        self._servicio_plantillas = servicio_plantillas
        self._adaptador_cartografia = adaptador_cartografia
        self._adaptador_llm = adaptador_llm
        self._validador_nom087 = validador_nom087
        self._servicio_gobernanza = servicio_gobernanza
        self._configuracion = configuracion

    def explicar_rutas_escenario(
        self,
        solicitud: SolicitudExplicarRutas,
        usuario: UsuarioAutenticado,
    ) -> RespuestaExplicarRutas:
        escenario = self._repositorio.obtener_escenario(solicitud.escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {solicitud.escenario_id}.")
        rutas = self._repositorio.listar_rutas_escenario(solicitud.escenario_id)
        if solicitud.rutas_ids:
            conjunto = set(solicitud.rutas_ids)
            rutas = [ruta for ruta in rutas if ruta.ruta_id in conjunto]
        if not rutas:
            raise ErrorNoEncontrado("No existen rutas optimizadas para explicar en este escenario.")
        auditoria = self._repositorio.obtener_auditoria_as_is(solicitud.escenario_id)
        carga_sin_pii = self._construir_resumen_numerico_sin_pii(rutas, auditoria)
        resumen_ejecutivo, explicaciones_dict = self._adaptador_llm.explicar_rutas(carga_sin_pii)
        respuesta = RespuestaExplicarRutas(
            escenario_id=solicitud.escenario_id,
            pii_enviado_a_llm=False,
            resumen_ejecutivo=resumen_ejecutivo,
            explicaciones_ruta=[
                ExplicacionRutaIndividual.model_validate(item) for item in explicaciones_dict
            ],
        )
        self._repositorio.guardar_explicacion_rutas(solicitud.escenario_id, respuesta)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.RUTA_EXPLICADA_IA,
            escenario_id=solicitud.escenario_id,
            version_plantilla=escenario.version_plantilla,
            detalles={"rutas_explicadas": [ruta.ruta_id for ruta in rutas]},
            libre_pii_verificado=True,
        )
        return respuesta

    def ajustar_paradas_manualmente(
        self,
        escenario_id: UUID,
        ruta_id: str,
        solicitud: SolicitudAjusteManualParadas,
        usuario: UsuarioAutenticado,
    ) -> RespuestaAjusteManualParadas:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        ruta = self._repositorio.obtener_ruta(escenario_id, ruta_id)
        if ruta is None:
            raise ErrorNoEncontrado(f"No se encontro la ruta {ruta_id}.")
        plantilla, reglas_blandas = self._servicio_plantillas.obtener_plantilla_y_reglas_efectivas(
            escenario_id,
        )
        paradas_nuevas = self._actualizar_paradas_y_caminatas(escenario_id, ruta, solicitud)
        coordenadas = [(p.ubicacion.latitud, p.ubicacion.longitud) for p in paradas_nuevas]
        patio = next(
            (p for p in escenario.patios if p.patio_id == ruta.patio_id), escenario.patios[0]
        )
        destino = (escenario.ubicacion_destino.latitud, escenario.ubicacion_destino.longitud)
        trayecto_vacio = self._adaptador_cartografia.calcular_trayecto(
            [(patio.ubicacion.latitud, patio.ubicacion.longitud), coordenadas[0]],
            ProveedorCartografia.OSRM,
            True,
        )
        trayecto_servicio = self._adaptador_cartografia.calcular_trayecto(
            [*coordenadas, destino],
            ProveedorCartografia.OSRM,
            True,
        )
        duracion_servicio_min = max(8, int(round(trayecto_servicio.duracion_segundos / 60.0)))
        duracion_total_min = duracion_servicio_min + max(
            3,
            int(round(trayecto_vacio.duracion_segundos / 60.0)),
        )
        validacion_dura = self._validador_nom087.validar_ruta_individual(
            duracion_conduccion_minutos=duracion_total_min,
            pasajeros_asignados=ruta.pasajeros_asignados,
            capacidad_vehiculo=ruta.capacidad_vehiculo,
            reglas_duras=plantilla.reglas_duras,
            coordenadas_paradas=coordenadas,
            turno_id=ruta.turno_id,
        )
        if not validacion_dura.es_valido:
            raise ErrorConflicto(
                mensaje=validacion_dura.motivo_bloqueo
                or "El ajuste manual infringe una Regla Dura bloqueante.",
                codigo="AJUSTE_MANUAL_BLOQUEADO_REGLA_DURA",
            )
        advertencias = self._detectar_advertencias_blandas(
            ruta.ruta_id,
            paradas_nuevas,
            duracion_servicio_min,
            reglas_blandas,
        )
        ruta_actualizada = self._reconstruir_ruta_ajustada(
            ruta=ruta,
            paradas_nuevas=paradas_nuevas,
            km_vacio=round(trayecto_vacio.distancia_metros / 1000.0, 2),
            km_servicio=round(trayecto_servicio.distancia_metros / 1000.0, 2),
            duracion_total_min=duracion_total_min,
            duracion_servicio_min=duracion_servicio_min,
            polilinea=trayecto_servicio.polilinea,
            advertencias=advertencias,
            reglas_blandas=reglas_blandas,
            validacion_nom087=self._validador_nom087.construir_validacion_nom087(
                duracion_total_min,
                plantilla.reglas_duras,
            ),
        )
        self._repositorio.actualizar_ruta(escenario_id, ruta_actualizada)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.DECISION_HUMANA_RUTA,
            escenario_id=escenario_id,
            version_plantilla=escenario.version_plantilla,
            detalles={
                "ruta_id": ruta_id,
                "accion": "AJUSTE_MANUAL_PARADAS",
                "advertencias": len(advertencias),
            },
        )
        return RespuestaAjusteManualParadas(ruta=ruta_actualizada, advertencias=advertencias)

    def registrar_decision_ruta(
        self,
        escenario_id: UUID,
        ruta_id: str,
        solicitud: SolicitudDecisionRuta,
        usuario: UsuarioAutenticado,
    ) -> RespuestaDecisionRuta:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        ruta = self._repositorio.obtener_ruta(escenario_id, ruta_id)
        if ruta is None:
            raise ErrorNoEncontrado(f"No se encontro la ruta {ruta_id}.")
        if solicitud.decision == EstadoAprobacionRuta.PENDIENTE:
            raise ErrorValidacionEntrada("La decision debe ser APROBADA, AJUSTADA o RECHAZADA.")
        if (
            solicitud.decision == EstadoAprobacionRuta.RECHAZADA
            and solicitud.motivo_rechazo is None
        ):
            raise ErrorValidacionEntrada(
                "Para rechazar una ruta es obligatorio indicar un motivo del catalogo.",
                codigo="MOTIVO_RECHAZO_OBLIGATORIO",
            )
        ruta_actualizada = ruta.model_copy(
            update={
                "estado_aprobacion": solicitud.decision,
                "motivo_rechazo": solicitud.motivo_rechazo
                if solicitud.decision == EstadoAprobacionRuta.RECHAZADA
                else None,
            },
        )
        self._repositorio.actualizar_ruta(escenario_id, ruta_actualizada)
        if escenario.estado == EstadoEscenario.OPTIMIZADO:
            self._repositorio.actualizar_escenario(
                escenario.model_copy(
                    update={
                        "estado": EstadoEscenario.EN_REVISION,
                        "actualizado_en": datetime.now(UTC),
                    },
                ),
            )
        tasa_adopcion = self._calcular_tasa_adopcion_escenario(escenario_id)
        registro = self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.DECISION_HUMANA_RUTA,
            escenario_id=escenario_id,
            version_plantilla=escenario.version_plantilla,
            detalles={
                "ruta_id": ruta_id,
                "decision": solicitud.decision.value,
                "motivo_rechazo": solicitud.motivo_rechazo.value
                if solicitud.motivo_rechazo
                else None,
                "notas": solicitud.notas,
                "tasa_adopcion_pct": tasa_adopcion,
            },
        )
        return RespuestaDecisionRuta(
            escenario_id=escenario_id,
            ruta_id=ruta_id,
            decision=solicitud.decision,
            motivo_rechazo=ruta_actualizada.motivo_rechazo,
            bitacora_id=registro.bitacora_id,
            tasa_adopcion_escenario_pct=tasa_adopcion,
            decidido_por=usuario.actor_id,
            decidido_en=registro.marca_tiempo,
        )

    def aprobar_escenario(
        self,
        escenario_id: UUID,
        solicitud: SolicitudAprobarEscenario | None,
        usuario: UsuarioAutenticado,
    ) -> EscenarioRespuesta:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        activas = self._validar_rutas_para_aprobacion(escenario_id)
        aprobado = escenario.model_copy(
            update={
                "estado": EstadoEscenario.APROBADO,
                "cumple_nom087": True,
                "actualizado_en": datetime.now(UTC),
            },
        )
        self._repositorio.actualizar_escenario(aprobado)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.ESCENARIO_APROBADO,
            escenario_id=escenario_id,
            version_plantilla=aprobado.version_plantilla,
            detalles={
                "comentarios": solicitud.comentarios if solicitud else None,
                "rutas_aprobadas": len(activas),
            },
        )
        return aprobado

    def _validar_rutas_para_aprobacion(self, escenario_id: UUID) -> list[PlanRuta]:
        rutas = self._repositorio.listar_rutas_escenario(escenario_id)
        if not rutas:
            raise ErrorConflicto(
                "No es posible aprobar un escenario sin rutas optimizadas.",
                codigo="ESCENARIO_SIN_RUTAS",
            )
        pendientes = [
            r.ruta_id for r in rutas if r.estado_aprobacion == EstadoAprobacionRuta.PENDIENTE
        ]
        if pendientes:
            raise ErrorConflicto(
                mensaje=(
                    f"Gate 4 bloqueado: faltan {len(pendientes)} rutas por revisar y aprobar "
                    f"({', '.join(pendientes[:4])})."
                ),
                codigo="RUTAS_PENDIENTES_APROBACION",
            )
        activas = [r for r in rutas if r.estado_aprobacion != EstadoAprobacionRuta.RECHAZADA]
        tiene_alerta_nom = any(not ruta.validacion_nom087.cumple for ruta in activas)
        if not activas or tiene_alerta_nom:
            raise ErrorConflicto(
                mensaje=(
                    "Gate 4 bloqueado: se requiere al menos una ruta aprobada y 0 alertas NOM-087."
                ),
                codigo="ALERTA_NOM087_O_SIN_APROBADAS",
            )
        return activas

    def _construir_resumen_numerico_sin_pii(
        self,
        rutas: list[PlanRuta],
        auditoria: Any,
    ) -> dict[str, Any]:
        linea_base = None
        if auditoria is not None:
            linea_base = {
                "total_routes": auditoria.total_rutas,
                "avg_occupancy_pct": auditoria.ocupacion_promedio_pct,
                "total_km": auditoria.km_totales,
                "standardization_score": auditoria.puntaje_estandarizacion,
            }
        return {
            "baseline": linea_base,
            "routes": [
                {
                    "route_id": r.ruta_id,
                    "shift_id": r.turno_id,
                    "depot_id": r.patio_id,
                    "vehicle_type": r.tipo_vehiculo.value,
                    "vehicle_capacity": r.capacidad_vehiculo,
                    "assigned_passengers": r.pasajeros_asignados,
                    "occupancy_pct": r.ocupacion_pct,
                    "total_km": r.km_totales,
                    "deadhead_km": r.km_vacio,
                    "max_passenger_onboard_minutes": r.tiempo_maximo_pasajero_a_bordo_minutos,
                    "arrival_buffer_achieved_minutes": r.holgura_llegada_lograda_minutos,
                    "standardization_score": r.puntaje_estandarizacion,
                    "carbon_intensity_gco2e_pax_km": r.intensidad_carbono_gco2e_pax_km,
                    "ev_candidate": r.candidata_ev,
                    "continuous_driving_minutes": r.validacion_nom087.minutos_conduccion_continua,
                }
                for r in rutas
            ],
        }

    def _actualizar_paradas_y_caminatas(
        self,
        escenario_id: UUID,
        ruta: PlanRuta,
        solicitud: SolicitudAjusteManualParadas,
    ) -> list[ParadaRuta]:
        pasajeros_mapa: dict[str, PasajeroAnonimizado] = {
            pax.token_pasajero: pax
            for pax in self._repositorio.obtener_pasajeros_escenario(escenario_id)
        }
        existentes = {parada.parada_id: parada for parada in ruta.paradas}
        actualizadas: list[ParadaRuta] = []
        for ajuste in sorted(solicitud.paradas, key=lambda item: item.secuencia):
            base = existentes.get(ajuste.parada_id)
            if base is None:
                raise ErrorNoEncontrado(
                    f"No se encontro la parada {ajuste.parada_id} en {ruta.ruta_id}."
                )
            caminatas = [
                calcular_distancia_haversine_metros(
                    pasajeros_mapa[token].latitud_nodo,
                    pasajeros_mapa[token].longitud_nodo,
                    ajuste.ubicacion.latitud,
                    ajuste.ubicacion.longitud,
                )
                for token in base.tokens_pasajeros
                if token in pasajeros_mapa
            ]
            caminata_max = (
                round(max(caminatas), 1) if caminatas else base.caminata_maxima_pasajero_m
            )
            caminata_prom = (
                round(sum(caminatas) / len(caminatas), 1)
                if caminatas
                else base.caminata_promedio_pasajero_m
            )
            actualizadas.append(
                base.model_copy(
                    update={
                        "secuencia": ajuste.secuencia,
                        "nombre": ajuste.nombre or base.nombre,
                        "ubicacion": ajuste.ubicacion,
                        "caminata_maxima_pasajero_m": caminata_max,
                        "caminata_promedio_pasajero_m": caminata_prom,
                    },
                ),
            )
        return actualizadas

    def _detectar_advertencias_blandas(
        self,
        ruta_id: str,
        paradas: list[ParadaRuta],
        duracion_servicio_min: int,
        reglas_blandas: ReglasBlandas,
    ) -> list[HallazgoAuditoria]:
        advertencias: list[HallazgoAuditoria] = []
        for parada in paradas:
            if parada.caminata_maxima_pasajero_m > reglas_blandas.radio_maximo_caminata_metros:
                advertencias.append(
                    HallazgoAuditoria(
                        codigo_ruta=ruta_id,
                        severidad=SeveridadHallazgo.ALTA,
                        regla_infringida=ReglaInfringida.RADIO_CAMINATA_EXCEDIDO,
                        mensaje=(
                            f"Al mover {parada.nombre}, la caminata maxima sube a "
                            f"{parada.caminata_maxima_pasajero_m:.0f} m (limite "
                            f"{reglas_blandas.radio_maximo_caminata_metros} m)."
                        ),
                        ubicacion=parada.ubicacion,
                    ),
                )
        if duracion_servicio_min > reglas_blandas.tiempo_maximo_a_bordo_minutos:
            advertencias.append(
                HallazgoAuditoria(
                    codigo_ruta=ruta_id,
                    severidad=SeveridadHallazgo.MEDIA,
                    regla_infringida=ReglaInfringida.TIEMPO_A_BORDO_EXCEDIDO,
                    mensaje=(
                        f"El ajuste eleva el tiempo a bordo a {duracion_servicio_min} min "
                        f"(limite {reglas_blandas.tiempo_maximo_a_bordo_minutos} min)."
                    ),
                    ubicacion=paradas[0].ubicacion,
                ),
            )
        return advertencias

    def _reconstruir_ruta_ajustada(
        self,
        ruta: PlanRuta,
        paradas_nuevas: list[ParadaRuta],
        km_vacio: float,
        km_servicio: float,
        duracion_total_min: int,
        duracion_servicio_min: int,
        polilinea: str,
        advertencias: list[HallazgoAuditoria],
        reglas_blandas: ReglasBlandas,
        validacion_nom087: Any,
    ) -> PlanRuta:
        km_totales = round(km_vacio + km_servicio, 2)
        litros = round(km_totales / self._configuracion.rendimiento_diesel_km_litro, 2)
        gramos_co2 = litros * self._configuracion.factor_emision_diesel_kg_co2e_litro * 1000.0
        intensidad = round(
            gramos_co2 / max(1.0, ruta.pasajeros_asignados * max(km_servicio, 1.0)),
            2,
        )
        km_diario = round(km_totales * 2.0, 2)
        candidata_ev = km_diario < reglas_blandas.maximo_km_diarios_candidata_ev
        puntaje = max(65.0, round(ruta.puntaje_estandarizacion - (len(advertencias) * 4.5), 2))
        return ruta.model_copy(
            update={
                "paradas": paradas_nuevas,
                "km_vacio": km_vacio,
                "km_totales": km_totales,
                "duracion_estimada_minutos": duracion_total_min,
                "tiempo_maximo_pasajero_a_bordo_minutos": duracion_servicio_min,
                "polilinea_geometria": polilinea,
                "litros_diesel_estimados": litros,
                "intensidad_carbono_gco2e_pax_km": intensidad,
                "candidata_ev": candidata_ev,
                "puntaje_estandarizacion": puntaje,
                "validacion_nom087": validacion_nom087,
                "estado_aprobacion": EstadoAprobacionRuta.AJUSTADA,
            },
        )

    def _calcular_tasa_adopcion_escenario(self, escenario_id: UUID) -> float:
        rutas = self._repositorio.listar_rutas_escenario(escenario_id)
        if not rutas:
            return 0.0
        adoptadas = sum(
            1
            for ruta in rutas
            if ruta.estado_aprobacion
            in (EstadoAprobacionRuta.APROBADA, EstadoAprobacionRuta.AJUSTADA)
        )
        return round((adoptadas / len(rutas)) * 100.0, 2)
