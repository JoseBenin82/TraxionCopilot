import math
import time
from collections import defaultdict
from datetime import UTC, datetime
from uuid import UUID

from aplicacion.adaptadores.cartografia import AdaptadorCartografia
from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.dominio.enumeraciones import (
    CodigoInfactibilidad,
    EstadoAprobacionRuta,
    EstadoEscenario,
    EstadoValidacionRegla,
    ModoObjetivo,
    ProveedorCartografia,
    TipoEventoAuditoria,
    TipoReglaParseada,
)
from aplicacion.dominio.geometria import (
    calcular_distancia_haversine_metros,
    hora_a_minutos,
    minutos_a_hora,
)
from aplicacion.errores import ErrorInfactibilidad, ErrorNoEncontrado, ErrorValidacionEntrada
from aplicacion.esquemas.escenarios import DefinicionTurno, EscenarioRespuesta
from aplicacion.esquemas.optimizacion import (
    ParadaRuta,
    PlanRuta,
    PresupuestoCausaSocial,
    RespuestaOptimizarRutas,
    SolicitudOptimizarRutas,
)
from aplicacion.esquemas.plantillas import PlantillaEstandar, ReglasBlandas
from aplicacion.esquemas.reglas_ia import ReglaParseada
from aplicacion.esquemas.sistema import PuntoGeografico
from aplicacion.repositorios.interfaz import PasajeroAnonimizado, RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.servicios.motor_clustering_vrp import (
    AgrupadorParadasGeoespacial,
    ParadaAgrupada,
    ResolvedorCvrptwOrTools,
    VehiculoCandidato,
)
from aplicacion.servicios.servicio_gobernanza import ServicioGobernanza
from aplicacion.servicios.servicio_plantillas import ServicioPlantillas
from aplicacion.servicios.validador_nom087 import ValidadorNom087Lft


class ServicioOptimizacionRutas:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        servicio_plantillas: ServicioPlantillas,
        adaptador_cartografia: AdaptadorCartografia,
        validador_nom087: ValidadorNom087Lft,
        servicio_gobernanza: ServicioGobernanza,
        configuracion: ConfiguracionAplicacion,
    ) -> None:
        self._repositorio = repositorio
        self._servicio_plantillas = servicio_plantillas
        self._adaptador_cartografia = adaptador_cartografia
        self._validador_nom087 = validador_nom087
        self._servicio_gobernanza = servicio_gobernanza
        self._configuracion = configuracion
        self._agrupador = AgrupadorParadasGeoespacial()
        self._resolvedor = ResolvedorCvrptwOrTools(
            tiempo_limite_segundos=configuracion.tiempo_limite_solver_segundos,
        )

    def optimizar_escenario(
        self,
        solicitud: SolicitudOptimizarRutas,
        usuario: UsuarioAutenticado,
    ) -> RespuestaOptimizarRutas:
        inicio = time.perf_counter()
        escenario = self._repositorio.obtener_escenario(solicitud.escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {solicitud.escenario_id}.")
        pasajeros = self._repositorio.obtener_pasajeros_escenario(solicitud.escenario_id)
        if not pasajeros:
            raise ErrorValidacionEntrada(
                "El escenario no cuenta con demanda anonimizada cargada (CU-01).",
            )
        plantilla, reglas_blandas = self._servicio_plantillas.obtener_plantilla_y_reglas_efectivas(
            solicitud.escenario_id,
        )
        reglas_confirmadas = [
            regla
            for regla in self._repositorio.listar_reglas_escenario(solicitud.escenario_id)
            if regla.estado_validacion == EstadoValidacionRegla.CONFIRMADA
        ]
        rutas_generadas, fuente_cartografia = self._ejecutar_optimizacion_turnos(
            escenario=escenario,
            pasajeros=pasajeros,
            plantilla=plantilla,
            reglas_blandas=reglas_blandas,
            reglas_confirmadas=reglas_confirmadas,
            solicitud=solicitud,
        )
        rutas_validadas = self._validador_nom087.validar_encadenamiento_turnos(
            rutas_generadas,
            plantilla.reglas_duras,
        )
        self._verificar_cumplimiento_bloqueante(rutas_validadas)
        tiempo_computo = round(time.perf_counter() - inicio, 2)
        self._repositorio.guardar_rutas_escenario(
            escenario_id=escenario.escenario_id,
            rutas=rutas_validadas,
            tiempo_computo_segundos=tiempo_computo,
        )
        escenario_actualizado = escenario.model_copy(
            update={
                "estado": EstadoEscenario.OPTIMIZADO,
                "cumple_nom087": True,
                "actualizado_en": datetime.now(UTC),
            },
        )
        self._repositorio.actualizar_escenario(escenario_actualizado)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.RUTAS_OPTIMIZADAS,
            escenario_id=escenario.escenario_id,
            version_plantilla=plantilla.version,
            detalles={
                "modo_objetivo": plantilla.modo_objetivo.value,
                "rutas_generadas": len(rutas_validadas),
                "tiempo_computo_segundos": tiempo_computo,
                "fuente_cartografia": fuente_cartografia,
            },
        )
        puntaje_prom = round(
            sum(ruta.puntaje_estandarizacion for ruta in rutas_validadas) / len(rutas_validadas),
            2,
        )
        return RespuestaOptimizarRutas(
            escenario_id=escenario.escenario_id,
            modo_objetivo=plantilla.modo_objetivo,
            tiempo_computo_segundos=tiempo_computo,
            fuente_determinista=f"OR-Tools CVRPTW + {fuente_cartografia} (0% calculo LLM)",
            cumplimiento_nom087_pct=100.0,
            puntaje_estandarizacion_promedio=puntaje_prom,
            rutas=rutas_validadas,
        )

    def listar_rutas(
        self,
        escenario_id: UUID,
        turno_id: str | None = None,
        solo_candidatas_ev: bool | None = None,
    ) -> list[PlanRuta]:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        return self._repositorio.listar_rutas_escenario(
            escenario_id=escenario_id,
            turno_id=turno_id,
            solo_candidatas_ev=solo_candidatas_ev,
        )

    def obtener_ruta(self, escenario_id: UUID, ruta_id: str) -> PlanRuta:
        ruta = self._repositorio.obtener_ruta(escenario_id, ruta_id)
        if ruta is None:
            raise ErrorNoEncontrado(f"No se encontro la ruta {ruta_id} en el escenario.")
        return ruta

    def _ejecutar_optimizacion_turnos(
        self,
        escenario: EscenarioRespuesta,
        pasajeros: list[PasajeroAnonimizado],
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        reglas_confirmadas: list[ReglaParseada],
        solicitud: SolicitudOptimizarRutas,
    ) -> tuple[list[PlanRuta], str]:
        por_turno: dict[str, list[PasajeroAnonimizado]] = defaultdict(list)
        for pasajero in pasajeros:
            por_turno[pasajero.turno_id].append(pasajero)
        rutas: list[PlanRuta] = []
        contador_ruta = 1
        fuente_cartografia = "OSRM"
        for turno in escenario.turnos:
            pasajeros_turno = por_turno.get(turno.turno_id, [])
            if not pasajeros_turno:
                continue
            rutas_turno, fuente_cartografia = self._optimizar_turno(
                escenario=escenario,
                turno=turno,
                pasajeros_turno=pasajeros_turno,
                plantilla=plantilla,
                reglas_blandas=reglas_blandas,
                reglas_confirmadas=reglas_confirmadas,
                solicitud=solicitud,
                contador_inicial=contador_ruta,
            )
            rutas.extend(rutas_turno)
            contador_ruta += len(rutas_turno)
        return (rutas, fuente_cartografia)

    def _optimizar_turno(
        self,
        escenario: EscenarioRespuesta,
        turno: DefinicionTurno,
        pasajeros_turno: list[PasajeroAnonimizado],
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        reglas_confirmadas: list[ReglaParseada],
        solicitud: SolicitudOptimizarRutas,
        contador_inicial: int,
    ) -> tuple[list[PlanRuta], str]:
        radio_efectivo, holgura_efectiva, zonas_efectivas, solo_vans = (
            self._aplicar_reglas_locales_turno(
                turno_id=turno.turno_id,
                plantilla=plantilla,
                reglas_blandas=reglas_blandas,
                reglas_confirmadas=reglas_confirmadas,
            )
        )
        vehiculos = self._seleccionar_flota_turno(
            escenario=escenario,
            pasajeros_turno=pasajeros_turno,
            modo_objetivo=plantilla.modo_objetivo,
            presupuesto_social=solicitud.presupuesto_causa_social,
            solo_vans=solo_vans,
        )
        capacidad_max_parada = min(14, max(v.capacidad for v in vehiculos))
        paradas = self._agrupador.agrupar_pasajeros_turno(
            turno_id=turno.turno_id,
            pasajeros=pasajeros_turno,
            radio_maximo_m=radio_efectivo,
            zonas_restringidas_ids=zonas_efectivas,
            capacidad_maxima_parada=capacidad_max_parada,
        )
        matriz_dist, matriz_dur, fuente = self._construir_matrices_solver(
            vehiculos=vehiculos,
            paradas=paradas,
            destino=escenario.ubicacion_destino,
            proveedor=solicitud.proveedor_cartografia,
            usar_trafico=solicitud.usar_trafico_historico,
        )
        max_km_unidad = self._calcular_tope_km_social(
            solicitud.presupuesto_causa_social,
            len(vehiculos),
        )
        soluciones = self._resolvedor.resolver_turno(
            vehiculos=vehiculos,
            paradas=paradas,
            matriz_distancias_m=matriz_dist,
            matriz_duraciones_min=matriz_dur,
            indices_inicio=list(range(len(vehiculos))),
            indice_destino=len(vehiculos) + len(paradas),
            modo_objetivo=plantilla.modo_objetivo,
            limite_conduccion_min=plantilla.reglas_duras.minutos_maximos_conduccion_continua,
            maximo_km_por_unidad=max_km_unidad,
        )
        if not soluciones:
            raise ErrorInfactibilidad(
                codigo=CodigoInfactibilidad.SOLVER_INFACTIBLE.value,
                mensaje=f"No se encontro solucion factible para el turno {turno.turno_id}.",
                restriccion_causante=(
                    f"Flota o ventana operativa insuficiente para {len(pasajeros_turno)} pasajeros "
                    f"en {turno.turno_id}."
                ),
                acciones_sugeridas=[
                    (
                        f"Relajar radio maximo de caminata de {radio_efectivo} m "
                        f"a {radio_efectivo + 100} m."
                    ),
                    "Asignar 1 unidad adicional en el patio mas cercano.",
                ],
            )
        rutas_plan = [
            self._construir_plan_ruta(
                escenario=escenario,
                turno=turno,
                plantilla=plantilla,
                reglas_blandas=reglas_blandas,
                holgura_efectiva=holgura_efectiva,
                radio_efectivo=radio_efectivo,
                vehiculo=vehiculos[sol.indice_vehiculo],
                paradas_ruta=[paradas[idx] for idx in sol.indices_paradas],
                numero_ruta=contador_inicial + pos,
                solicitud=solicitud,
            )
            for pos, sol in enumerate(soluciones)
        ]
        return (rutas_plan, fuente)

    def _aplicar_reglas_locales_turno(
        self,
        turno_id: str,
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        reglas_confirmadas: list[ReglaParseada],
    ) -> tuple[int, int, list[str], bool]:
        radio = reglas_blandas.radio_maximo_caminata_metros
        holgura = reglas_blandas.holgura_llegada_minutos
        zonas = list(plantilla.reglas_duras.zonas_restringidas_ids)
        solo_vans = False
        for regla in reglas_confirmadas:
            if not self._regla_aplica_a_turno(regla, turno_id):
                continue
            if regla.tipo_regla == TipoReglaParseada.AJUSTAR_RADIO_CAMINATA:
                radio = int(regla.parametros.get("max_walking_radius_meters", radio))
            elif regla.tipo_regla == TipoReglaParseada.AJUSTAR_HOLGURA_LLEGADA:
                holgura = int(regla.parametros.get("arrival_buffer_minutes", holgura))
            elif regla.tipo_regla == TipoReglaParseada.EVITAR_ZONA_POR_TURNO:
                zona_id = str(regla.parametros.get("restricted_zone_id", ""))
                if zona_id and zona_id not in zonas:
                    zonas.append(zona_id)
            elif regla.tipo_regla == TipoReglaParseada.RESTRICCION_VEHICULO_CORREDOR:
                solo_vans = True
        return (radio, holgura, zonas, solo_vans)

    def _regla_aplica_a_turno(self, regla: ReglaParseada, turno_id: str) -> bool:
        if not regla.turnos_objetivo:
            return True
        turno_upper = turno_id.upper()
        for objetivo in regla.turnos_objetivo:
            objetivo_upper = objetivo.upper()
            if objetivo_upper == turno_upper:
                return True
            if objetivo_upper == "NOCTURNO" and turno_upper in ("TURNO_3", "NOCTURNO"):
                return True
        return False

    def _seleccionar_flota_turno(
        self,
        escenario: EscenarioRespuesta,
        pasajeros_turno: list[PasajeroAnonimizado],
        modo_objetivo: ModoObjetivo,
        presupuesto_social: PresupuestoCausaSocial | None,
        solo_vans: bool,
    ) -> list[VehiculoCandidato]:
        lat_prom = sum(p.latitud_nodo for p in pasajeros_turno) / len(pasajeros_turno)
        lon_prom = sum(p.longitud_nodo for p in pasajeros_turno) / len(pasajeros_turno)
        candidatos = self._expandir_flota_ordenada(escenario, lat_prom, lon_prom, solo_vans)
        capacidad_total = sum(v.capacidad for v in candidatos)
        demanda_total = len(pasajeros_turno)
        if modo_objetivo == ModoObjetivo.MINIMIZAR_COSTO_KM and capacidad_total < demanda_total:
            raise ErrorInfactibilidad(
                codigo=CodigoInfactibilidad.SOLVER_INFACTIBLE.value,
                mensaje="Capacidad de flota insuficiente para cubrir la demanda del turno.",
                restriccion_causante=(
                    f"Demanda de {demanda_total} pasajeros supera capacidad total disponible "
                    f"({capacidad_total} plazas)."
                ),
                acciones_sugeridas=[
                    "Agregar 1 autobus (40-45 pax) o van adicional en el patio mas cercano.",
                    "Verificar si existe restriccion de corredor solo para vans.",
                ],
            )
        seleccionados = self._elegir_combinacion_alta_ocupacion(candidatos, demanda_total)
        if (
            modo_objetivo == ModoObjetivo.MAXIMIZAR_BENEFICIARIOS
            and presupuesto_social is not None
            and presupuesto_social.maximo_unidades_donadas is not None
        ):
            return seleccionados[: presupuesto_social.maximo_unidades_donadas]
        return seleccionados

    def _expandir_flota_ordenada(
        self,
        escenario: EscenarioRespuesta,
        lat_ref: float,
        lon_ref: float,
        solo_vans: bool,
    ) -> list[VehiculoCandidato]:
        patios_ordenados = sorted(
            escenario.patios,
            key=lambda patio: calcular_distancia_haversine_metros(
                patio.ubicacion.latitud,
                patio.ubicacion.longitud,
                lat_ref,
                lon_ref,
            ),
        )
        vehiculos: list[VehiculoCandidato] = []
        for patio in patios_ordenados:
            for flota in patio.flota_disponible:
                if solo_vans and "VAN" not in flota.tipo_vehiculo.value:
                    continue
                for _ in range(flota.cantidad):
                    vehiculos.append(
                        VehiculoCandidato(
                            patio_id=patio.patio_id,
                            latitud_patio=patio.ubicacion.latitud,
                            longitud_patio=patio.ubicacion.longitud,
                            tipo_vehiculo=flota.tipo_vehiculo,
                            capacidad=flota.capacidad,
                            es_electrico=flota.es_electrico,
                        ),
                    )
        return vehiculos

    def _elegir_combinacion_alta_ocupacion(
        self,
        candidatos: list[VehiculoCandidato],
        demanda_total: int,
    ) -> list[VehiculoCandidato]:
        buses = [v for v in candidatos if v.capacidad >= 35]
        vans = [v for v in candidatos if v.capacidad < 35]
        seleccionados: list[VehiculoCandidato] = []
        restante = demanda_total
        for bus in buses:
            if restante >= int(bus.capacidad * 0.72):
                seleccionados.append(bus)
                restante -= bus.capacidad
        for van in vans:
            if restante <= 0:
                break
            seleccionados.append(van)
            restante -= van.capacidad
        for bus in buses:
            if restante <= 0:
                break
            if bus not in seleccionados:
                seleccionados.append(bus)
                restante -= bus.capacidad
        return seleccionados or candidatos[:1]

    def _construir_matrices_solver(
        self,
        vehiculos: list[VehiculoCandidato],
        paradas: list[ParadaAgrupada],
        destino: PuntoGeografico,
        proveedor: ProveedorCartografia,
        usar_trafico: bool,
    ) -> tuple[list[list[int]], list[list[int]], str]:
        puntos = [
            *[(v.latitud_patio, v.longitud_patio) for v in vehiculos],
            *[(p.latitud, p.longitud) for p in paradas],
            (destino.latitud, destino.longitud),
        ]
        matriz = self._adaptador_cartografia.calcular_matriz_distancias_tiempos(
            puntos=puntos,
            proveedor=proveedor,
            usar_trafico_historico=usar_trafico,
        )
        dist_int = [[int(round(valor)) for valor in fila] for fila in matriz.distancias_metros]
        dur_int = [
            [max(1, int(math.ceil(valor / 60.0))) if valor > 0 else 0 for valor in fila]
            for fila in matriz.duraciones_segundos
        ]
        return (dist_int, dur_int, matriz.fuente_real)

    def _calcular_tope_km_social(
        self,
        presupuesto: PresupuestoCausaSocial | None,
        cantidad_vehiculos: int,
    ) -> float | None:
        if presupuesto is None or presupuesto.maximo_km_donados is None:
            return None
        return max(10.0, presupuesto.maximo_km_donados / max(1, cantidad_vehiculos))

    def _construir_plan_ruta(
        self,
        escenario: EscenarioRespuesta,
        turno: DefinicionTurno,
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        holgura_efectiva: int,
        radio_efectivo: int,
        vehiculo: VehiculoCandidato,
        paradas_ruta: list[ParadaAgrupada],
        numero_ruta: int,
        solicitud: SolicitudOptimizarRutas,
    ) -> PlanRuta:
        destino = (escenario.ubicacion_destino.latitud, escenario.ubicacion_destino.longitud)
        punto_patio = (vehiculo.latitud_patio, vehiculo.longitud_patio)
        puntos_paradas = [(p.latitud, p.longitud) for p in paradas_ruta]
        trayecto_vacio = self._adaptador_cartografia.calcular_trayecto(
            [punto_patio, puntos_paradas[0]],
            solicitud.proveedor_cartografia,
            solicitud.usar_trafico_historico,
        )
        trayecto_servicio = self._adaptador_cartografia.calcular_trayecto(
            [*puntos_paradas, destino],
            solicitud.proveedor_cartografia,
            solicitud.usar_trafico_historico,
        )
        km_vacio = round(trayecto_vacio.distancia_metros / 1000.0, 2)
        km_servicio = round(trayecto_servicio.distancia_metros / 1000.0, 2)
        km_totales = round(km_vacio + km_servicio, 2)
        km_circuito_diario = round((km_servicio * 2.0) + (km_vacio * 2.0), 2)
        duracion_servicio_min = max(8, int(round(trayecto_servicio.duracion_segundos / 60.0)))
        duracion_vacio_min = max(3, int(round(trayecto_vacio.duracion_segundos / 60.0)))
        duracion_total_min = duracion_servicio_min + duracion_vacio_min
        eta_min = hora_a_minutos(turno.hora_llegada) - holgura_efectiva
        inicio_servicio_min = eta_min - duracion_servicio_min
        paradas_dto = self._construir_paradas_dto(
            paradas_ruta,
            inicio_servicio_min,
            duracion_servicio_min,
        )
        pasajeros_asignados = sum(len(p.tokens_pasajeros) for p in paradas_ruta)
        ocupacion_pct = round((pasajeros_asignados / vehiculo.capacidad) * 100.0, 2)
        litros_diesel = round(km_totales / self._configuracion.rendimiento_diesel_km_litro, 2)
        gramos_co2 = (
            litros_diesel * self._configuracion.factor_emision_diesel_kg_co2e_litro * 1000.0
        )
        intensidad_carbono = round(
            gramos_co2 / max(1.0, pasajeros_asignados * max(km_servicio, 1.0)),
            2,
        )
        candidata_ev = km_circuito_diario < reglas_blandas.maximo_km_diarios_candidata_ev
        motivo_ev = (
            f"Circuito urbano de {km_circuito_diario:.1f} km/dia con retorno a {vehiculo.patio_id} "
            f"(< {reglas_blandas.maximo_km_diarios_candidata_ev:.0f} km/dia)."
            if candidata_ev
            else None
        )
        puntaje = self._calcular_puntaje_ruta(
            ocupacion_pct=ocupacion_pct,
            duracion_servicio_min=duracion_servicio_min,
            paradas_ruta=paradas_ruta,
            radio_efectivo=radio_efectivo,
            reglas_blandas=reglas_blandas,
        )
        return PlanRuta(
            ruta_id=f"RUTA-OPT-{numero_ruta:02d}",
            escenario_id=escenario.escenario_id,
            turno_id=turno.turno_id,
            patio_id=vehiculo.patio_id,
            tipo_vehiculo=vehiculo.tipo_vehiculo,
            capacidad_vehiculo=vehiculo.capacidad,
            pasajeros_asignados=pasajeros_asignados,
            ocupacion_pct=ocupacion_pct,
            km_totales=km_totales,
            km_vacio=km_vacio,
            duracion_estimada_minutos=duracion_total_min,
            tiempo_maximo_pasajero_a_bordo_minutos=duracion_servicio_min,
            hora_eta_destino=minutos_a_hora(eta_min),
            holgura_llegada_lograda_minutos=holgura_efectiva,
            puntaje_estandarizacion=puntaje,
            validacion_nom087=self._validador_nom087.construir_validacion_nom087(
                duracion_total_min,
                plantilla.reglas_duras,
            ),
            candidata_ev=candidata_ev,
            motivo_candidata_ev=motivo_ev,
            intensidad_carbono_gco2e_pax_km=intensidad_carbono,
            litros_diesel_estimados=litros_diesel,
            estado_aprobacion=EstadoAprobacionRuta.PENDIENTE,
            motivo_rechazo=None,
            polilinea_geometria=trayecto_servicio.polilinea,
            paradas=paradas_dto,
        )

    def _construir_paradas_dto(
        self,
        paradas_ruta: list[ParadaAgrupada],
        inicio_servicio_min: int,
        duracion_servicio_min: int,
    ) -> list[ParadaRuta]:
        cantidad = len(paradas_ruta)
        paso_min = duracion_servicio_min / max(1, cantidad)
        resultado: list[ParadaRuta] = []
        for indice, parada in enumerate(paradas_ruta):
            minuto_parada = int(round(inicio_servicio_min + (indice * paso_min)))
            resultado.append(
                ParadaRuta(
                    parada_id=parada.parada_id,
                    secuencia=indice + 1,
                    nombre=parada.nombre,
                    ubicacion=PuntoGeografico(
                        latitud=parada.latitud,
                        longitud=parada.longitud,
                    ),
                    radio_geocerca_metros=50.0,
                    hora_llegada_programada=minutos_a_hora(minuto_parada),
                    cantidad_pasajeros_abordando=len(parada.tokens_pasajeros),
                    tokens_pasajeros=list(parada.tokens_pasajeros),
                    caminata_maxima_pasajero_m=parada.caminata_maxima_m,
                    caminata_promedio_pasajero_m=parada.caminata_promedio_m,
                ),
            )
        return resultado

    def _calcular_puntaje_ruta(
        self,
        ocupacion_pct: float,
        duracion_servicio_min: int,
        paradas_ruta: list[ParadaAgrupada],
        radio_efectivo: int,
        reglas_blandas: ReglasBlandas,
    ) -> float:
        puntaje = 100.0
        if ocupacion_pct < reglas_blandas.ocupacion_objetivo_pct:
            puntaje -= min(10.0, (reglas_blandas.ocupacion_objetivo_pct - ocupacion_pct) * 0.35)
        if duracion_servicio_min > reglas_blandas.tiempo_maximo_a_bordo_minutos:
            puntaje -= min(
                12.0, (duracion_servicio_min - reglas_blandas.tiempo_maximo_a_bordo_minutos) * 0.5
            )
        excesos = sum(1 for p in paradas_ruta if p.caminata_maxima_m > radio_efectivo)
        puntaje -= excesos * 2.5
        return max(70.0, round(puntaje, 2))

    def _verificar_cumplimiento_bloqueante(self, rutas: list[PlanRuta]) -> None:
        for ruta in rutas:
            if not ruta.validacion_nom087.cumple:
                raise ErrorInfactibilidad(
                    codigo=CodigoInfactibilidad.VIOLACION_BLOQUEANTE_NOM087.value,
                    mensaje=(
                        f"Bloqueo NOM-087 en {ruta.ruta_id}: conduccion continua excede 5 horas."
                    ),
                    restriccion_causante=(
                        f"Conduccion continua de {ruta.duracion_estimada_minutos} min en "
                        f"{ruta.ruta_id}."
                    ),
                    acciones_sugeridas=[
                        "Dividir la ruta en dos circuitos mas cortos.",
                        "Programar relevo de operador con descanso obligatorio de 30 minutos.",
                    ],
                )
