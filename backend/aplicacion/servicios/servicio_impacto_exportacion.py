import csv
import io
from collections import defaultdict
from datetime import UTC, datetime
from uuid import UUID, uuid4

from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.dominio.enumeraciones import (
    EstadoAprobacionRuta,
    EstadoDespachoTaas,
    EstadoEscenario,
    ModoObjetivo,
    TipoEventoAuditoria,
    TipoLineaBaseComparativa,
    TipoVehiculo,
)
from aplicacion.dominio.geometria import construir_circulo_geocerca, decodificar_polilinea
from aplicacion.errores import ErrorConflicto, ErrorNoEncontrado
from aplicacion.esquemas.auditoria_as_is import ResultadoAuditoriaAsIs
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.esquemas.impacto_exportacion import (
    CaracteristicaGeoJson,
    ColeccionGeoJson,
    DespachoTaas,
    GeometriaGeoJson,
    ManifiestoRutasExport,
    MetricasFinanzas,
    MetricasImpactoSocial,
    MetricasOperacion,
    MetricasPersonas,
    MetricasPlanetaAsg,
    RespuestaPublicarTaas,
    ResumenFlotaExport,
    ResumenPatioFlota,
    RutaManifiestoExport,
    SolicitudPublicarTaas,
    TableroImpacto,
    UnidadAsignadaPatio,
)
from aplicacion.esquemas.optimizacion import PlanRuta
from aplicacion.esquemas.plantillas import PlantillaEstandar, ReglasBlandas
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.servicios.servicio_gobernanza import ServicioGobernanza
from aplicacion.servicios.servicio_plantillas import ServicioPlantillas


class ServicioImpactoExportacion:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        servicio_plantillas: ServicioPlantillas,
        servicio_gobernanza: ServicioGobernanza,
        configuracion: ConfiguracionAplicacion,
    ) -> None:
        self._repositorio = repositorio
        self._servicio_plantillas = servicio_plantillas
        self._servicio_gobernanza = servicio_gobernanza
        self._configuracion = configuracion

    def obtener_tablero_impacto(self, escenario_id: UUID) -> TableroImpacto:
        escenario = self._obtener_escenario_o_fallar(escenario_id)
        rutas = self._repositorio.listar_rutas_escenario(escenario_id)
        if not rutas:
            raise ErrorNoEncontrado("No existen rutas optimizadas para calcular impacto.")
        plantilla, reglas_blandas = self._servicio_plantillas.obtener_plantilla_y_reglas_efectivas(
            escenario_id,
        )
        auditoria = self._repositorio.obtener_auditoria_as_is(escenario_id)
        return self._construir_tablero(escenario, plantilla, reglas_blandas, rutas, auditoria)

    def generar_csv_reporte_impacto(self, escenario_id: UUID) -> str:
        tablero = self.obtener_tablero_impacto(escenario_id)
        salida = io.StringIO()
        escritor = csv.writer(salida)
        escritor.writerow(["pilar", "indicador", "valor"])
        filas = [
            (
                "Operacion",
                "Score Estandarizacion Antes",
                tablero.operacion.puntaje_estandarizacion_antes,
            ),
            (
                "Operacion",
                "Score Estandarizacion Despues",
                tablero.operacion.puntaje_estandarizacion_despues,
            ),
            (
                "Operacion",
                "Ocupacion Promedio Antes (%)",
                tablero.operacion.ocupacion_promedio_pct_antes,
            ),
            (
                "Operacion",
                "Ocupacion Promedio Despues (%)",
                tablero.operacion.ocupacion_promedio_pct_despues,
            ),
            ("Operacion", "Unidades Antes", tablero.operacion.unidades_requeridas_antes),
            ("Operacion", "Unidades Despues", tablero.operacion.unidades_requeridas_despues),
            ("Operacion", "Puntualidad OTIF (%)", tablero.operacion.puntualidad_otif_pct),
            ("Finanzas", "Km Evitados Diarios", tablero.finanzas.km_totales_evitados_diarios),
            ("Finanzas", "Reduccion Km Vacio (%)", tablero.finanzas.reduccion_km_vacio_pct),
            (
                "Finanzas",
                "Litros Diesel Ahorrados Mensuales",
                tablero.finanzas.litros_diesel_ahorrados_mensuales,
            ),
            (
                "Finanzas",
                "Ahorro Marginal Combustible Mensual (MXN)",
                tablero.finanzas.ahorro_marginal_combustible_mensual_mxn,
            ),
            (
                "Finanzas",
                "Ahorro Costo Total Mensual (MXN)",
                tablero.finanzas.ahorro_costo_total_mensual_mxn,
            ),
            ("Personas", "Cumplimiento NOM-087 (%)", tablero.personas.cumplimiento_nom087_lft_pct),
            (
                "Personas",
                "Cumplimiento Radio Caminata (%)",
                tablero.personas.cumplimiento_radio_caminata_pct,
            ),
            (
                "Planeta",
                "Intensidad Carbono Antes (gCO2e/pax-km)",
                tablero.planeta_asg.intensidad_carbono_antes_gco2e_pax_km,
            ),
            (
                "Planeta",
                "Intensidad Carbono Despues (gCO2e/pax-km)",
                tablero.planeta_asg.intensidad_carbono_despues_gco2e_pax_km,
            ),
            (
                "Planeta",
                "Emisiones Evitadas Anuales (tCO2e)",
                tablero.planeta_asg.emisiones_evitadas_anuales_tco2e,
            ),
            ("Planeta", "Rutas Candidatas EV", tablero.planeta_asg.cantidad_rutas_candidatas_ev),
        ]
        for fila in filas:
            escritor.writerow(fila)
        return salida.getvalue()

    def exportar_manifiesto_json(self, escenario_id: UUID) -> ManifiestoRutasExport:
        escenario, rutas = self._validar_gate_5_exportacion(escenario_id)
        return ManifiestoRutasExport(
            escenario_id=escenario_id,
            aprobado_en=escenario.actualizado_en,
            version_plantilla=escenario.version_plantilla or "2026.1",
            rutas=[
                RutaManifiestoExport(
                    ruta_id=r.ruta_id,
                    turno_id=r.turno_id,
                    patio_id=r.patio_id,
                    tipo_vehiculo=r.tipo_vehiculo,
                    paradas=r.paradas,
                )
                for r in rutas
            ],
        )

    def exportar_manifiesto_csv(self, escenario_id: UUID) -> str:
        manifiesto = self.exportar_manifiesto_json(escenario_id)
        salida = io.StringIO()
        escritor = csv.writer(salida)
        escritor.writerow(
            [
                "route_id",
                "shift_id",
                "depot_id",
                "vehicle_type",
                "stop_id",
                "sequence",
                "stop_name",
                "lat",
                "lon",
                "scheduled_arrival_time",
                "boarding_passengers_count",
                "passenger_tokens",
            ],
        )
        for ruta in manifiesto.rutas:
            for parada in ruta.paradas:
                escritor.writerow(
                    [
                        ruta.ruta_id,
                        ruta.turno_id,
                        ruta.patio_id,
                        ruta.tipo_vehiculo.value,
                        parada.parada_id,
                        parada.secuencia,
                        parada.nombre,
                        parada.ubicacion.latitud,
                        parada.ubicacion.longitud,
                        parada.hora_llegada_programada,
                        parada.cantidad_pasajeros_abordando,
                        "|".join(parada.tokens_pasajeros),
                    ],
                )
        return salida.getvalue()

    def exportar_geojson(self, escenario_id: UUID) -> ColeccionGeoJson:
        _, rutas = self._validar_gate_5_exportacion(escenario_id)
        caracteristicas: list[CaracteristicaGeoJson] = []
        for ruta in rutas:
            puntos_linea = decodificar_polilinea(ruta.polilinea_geometria)
            if len(puntos_linea) >= 2:
                caracteristicas.append(
                    CaracteristicaGeoJson(
                        geometria=GeometriaGeoJson(
                            tipo="LineString",
                            coordenadas=[[lon, lat] for lat, lon in puntos_linea],
                        ),
                        propiedades={
                            "feature_kind": "ROUTE_TRACE",
                            "route_id": ruta.ruta_id,
                            "shift_id": ruta.turno_id,
                            "vehicle_type": ruta.tipo_vehiculo.value,
                            "ev_candidate": ruta.candidata_ev,
                            "occupancy_pct": ruta.ocupacion_pct,
                        },
                    ),
                )
            for parada in ruta.paradas:
                caracteristicas.append(
                    CaracteristicaGeoJson(
                        geometria=GeometriaGeoJson(
                            tipo="Point",
                            coordenadas=[parada.ubicacion.longitud, parada.ubicacion.latitud],
                        ),
                        propiedades={
                            "feature_kind": "STOP_POINT",
                            "route_id": ruta.ruta_id,
                            "stop_id": parada.parada_id,
                            "sequence": parada.secuencia,
                            "scheduled_arrival_time": parada.hora_llegada_programada,
                            "boarding_passengers_count": parada.cantidad_pasajeros_abordando,
                        },
                    ),
                )
                anillo = construir_circulo_geocerca(
                    parada.ubicacion.latitud,
                    parada.ubicacion.longitud,
                    parada.radio_geocerca_metros,
                )
                caracteristicas.append(
                    CaracteristicaGeoJson(
                        geometria=GeometriaGeoJson(tipo="Polygon", coordenadas=[anillo]),
                        propiedades={
                            "feature_kind": "STOP_GEOFENCE",
                            "route_id": ruta.ruta_id,
                            "stop_id": parada.parada_id,
                            "geofence_radius_meters": parada.radio_geocerca_metros,
                        },
                    ),
                )
        return ColeccionGeoJson(caracteristicas=caracteristicas)

    def exportar_resumen_flota_json(self, escenario_id: UUID) -> ResumenFlotaExport:
        escenario, rutas = self._validar_gate_5_exportacion(escenario_id)
        nombres_patio = {patio.patio_id: patio.nombre for patio in escenario.patios}
        conteo: dict[str, dict[TipoVehiculo, list[int]]] = defaultdict(dict)
        for ruta in rutas:
            por_tipo = conteo[ruta.patio_id]
            par = por_tipo.get(ruta.tipo_vehiculo, [0, 0])
            par[0] += 1
            par[1] += 1 if ruta.candidata_ev else 0
            por_tipo[ruta.tipo_vehiculo] = par
        por_patio = [
            ResumenPatioFlota(
                patio_id=patio_id,
                nombre_patio=nombres_patio.get(patio_id, patio_id),
                unidades_asignadas=[
                    UnidadAsignadaPatio(
                        tipo_vehiculo=tipo_veh,
                        cantidad=totales[0],
                        unidades_candidatas_ev=totales[1],
                    )
                    for tipo_veh, totales in tipos.items()
                ],
            )
            for patio_id, tipos in sorted(conteo.items())
        ]
        return ResumenFlotaExport(
            escenario_id=escenario_id,
            total_unidades=len(rutas),
            por_patio=por_patio,
        )

    def exportar_resumen_flota_csv(self, escenario_id: UUID) -> str:
        resumen = self.exportar_resumen_flota_json(escenario_id)
        salida = io.StringIO()
        escritor = csv.writer(salida)
        escritor.writerow(["depot_id", "depot_name", "vehicle_type", "count", "ev_candidate_units"])
        for patio in resumen.por_patio:
            for unidad in patio.unidades_asignadas:
                escritor.writerow(
                    [
                        patio.patio_id,
                        patio.nombre_patio,
                        unidad.tipo_vehiculo.value,
                        unidad.cantidad,
                        unidad.unidades_candidatas_ev,
                    ],
                )
        return salida.getvalue()

    def publicar_en_taas(
        self,
        escenario_id: UUID,
        solicitud: SolicitudPublicarTaas,
        usuario: UsuarioAutenticado,
    ) -> RespuestaPublicarTaas:
        escenario, rutas = self._validar_gate_5_exportacion(escenario_id)
        ahora = datetime.now(UTC)
        despachos = [
            DespachoTaas(
                sistema_destino=sistema,
                estado=EstadoDespachoTaas.PUBLICADO,
                referencia_externa_id=f"{sistema.value}-{str(uuid4())[:8].upper()}",
            )
            for sistema in solicitud.sistemas_destino
        ]
        self._repositorio.actualizar_escenario(
            escenario.model_copy(
                update={"estado": EstadoEscenario.PUBLICADO_TAAS, "actualizado_en": ahora},
            ),
        )
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.TAAS_PUBLICADO,
            escenario_id=escenario_id,
            version_plantilla=escenario.version_plantilla,
            detalles={
                "sistemas_destino": [s.value for s in solicitud.sistemas_destino],
                "rutas_publicadas": len(rutas),
            },
        )
        return RespuestaPublicarTaas(
            escenario_id=escenario_id,
            publicado_en=ahora,
            despachos=despachos,
        )

    def _obtener_escenario_o_fallar(self, escenario_id: UUID) -> EscenarioRespuesta:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        return escenario

    def _validar_gate_5_exportacion(
        self,
        escenario_id: UUID,
    ) -> tuple[EscenarioRespuesta, list[PlanRuta]]:
        escenario = self._obtener_escenario_o_fallar(escenario_id)
        if escenario.estado not in (EstadoEscenario.APROBADO, EstadoEscenario.PUBLICADO_TAAS):
            raise ErrorConflicto(
                mensaje=(
                    "Gate 5 — Exportacion bloqueada: el escenario debe estar en estado APROBADO "
                    "(CU-06) antes de exportar o publicar hacia el ecosistema TaaS."
                ),
                codigo="EXPORTACION_BLOQUEADA_NO_APROBADO",
            )
        rutas_activas = [
            ruta
            for ruta in self._repositorio.listar_rutas_escenario(escenario_id)
            if ruta.estado_aprobacion != EstadoAprobacionRuta.RECHAZADA
        ]
        if not escenario.cumple_nom087 or any(
            not ruta.validacion_nom087.cumple for ruta in rutas_activas
        ):
            raise ErrorConflicto(
                mensaje="Gate 5 — Exportacion bloqueada por alertas activas NOM-087.",
                codigo="EXPORTACION_BLOQUEADA_NOM087",
            )
        return (escenario, rutas_activas)

    def _construir_tablero(
        self,
        escenario: EscenarioRespuesta,
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        rutas: list[PlanRuta],
        auditoria: ResultadoAuditoriaAsIs | None,
    ) -> TableroImpacto:
        km_despues = sum(r.km_totales for r in rutas)
        km_vacio_despues = sum(r.km_vacio for r in rutas)
        unidades_despues = len(rutas)
        ocupacion_despues = sum(r.ocupacion_pct for r in rutas) / unidades_despues
        puntaje_despues = sum(r.puntaje_estandarizacion for r in rutas) / unidades_despues
        intensidad_despues = (
            sum(r.intensidad_carbono_gco2e_pax_km for r in rutas) / unidades_despues
        )
        tipo_base, antes = self._resolver_linea_base(
            auditoria,
            km_despues,
            km_vacio_despues,
            unidades_despues,
        )
        km_evitados_diarios = max(0.0, round(antes["km_total"] - km_despues, 2))
        reduccion_vacio_pct = (
            round(((antes["km_vacio"] - km_vacio_despues) / antes["km_vacio"]) * 100.0, 2)
            if antes["km_vacio"] > 0
            else 0.0
        )
        litros_mensuales = round(
            (km_evitados_diarios / self._configuracion.rendimiento_diesel_km_litro)
            * self._configuracion.dias_operativos_mes,
            2,
        )
        ahorro_marginal_mxn = round(
            litros_mensuales * self._configuracion.precio_diesel_litro_mxn,
            2,
        )
        unidades_reducidas = max(0, antes["unidades"] - unidades_despues)
        ahorro_total_mxn = (
            round(
                km_evitados_diarios
                * self._configuracion.costo_total_km_mxn
                * self._configuracion.dias_operativos_mes,
                2,
            )
            if unidades_reducidas > 0
            else ahorro_marginal_mxn
        )
        costo_base_mensual = (
            antes["km_total"]
            * self._configuracion.costo_total_km_mxn
            * self._configuracion.dias_operativos_mes
        )
        reduccion_costo_pct = (
            round((ahorro_total_mxn / costo_base_mensual) * 100.0, 2)
            if costo_base_mensual > 0
            else 0.0
        )
        operacion = self._construir_metricas_operacion(
            rutas,
            antes,
            puntaje_despues,
            ocupacion_despues,
            reglas_blandas,
        )
        personas = self._construir_metricas_personas(rutas, reglas_blandas)
        planeta = self._construir_metricas_planeta(
            rutas,
            antes["intensidad_carbono"],
            intensidad_despues,
            litros_mensuales,
        )
        social = self._construir_impacto_social(plantilla, rutas, km_despues)
        return TableroImpacto(
            escenario_id=escenario.escenario_id,
            tipo_linea_base_comparativa=tipo_base,
            operacion=operacion,
            finanzas=MetricasFinanzas(
                km_totales_evitados_diarios=km_evitados_diarios,
                reduccion_km_vacio_pct=reduccion_vacio_pct,
                litros_diesel_ahorrados_mensuales=litros_mensuales,
                ahorro_marginal_combustible_mensual_mxn=ahorro_marginal_mxn,
                cantidad_unidades_reducidas=unidades_reducidas,
                ahorro_costo_total_mensual_mxn=ahorro_total_mxn,
                reduccion_costo_directo_pct=reduccion_costo_pct,
            ),
            personas=personas,
            planeta_asg=planeta,
            impacto_social=social,
        )

    def _resolver_linea_base(
        self,
        auditoria: ResultadoAuditoriaAsIs | None,
        km_despues: float,
        km_vacio_despues: float,
        unidades_despues: int,
    ) -> tuple[TipoLineaBaseComparativa, dict[str, float | int]]:
        if auditoria is not None:
            return (
                TipoLineaBaseComparativa.AUDITORIA_AS_IS,
                {
                    "puntaje": auditoria.puntaje_estandarizacion,
                    "unidades": auditoria.total_rutas,
                    "ocupacion": auditoria.ocupacion_promedio_pct,
                    "km_total": auditoria.km_totales,
                    "km_vacio": auditoria.km_vacio,
                    "intensidad_carbono": auditoria.intensidad_carbono_gco2e_pax_km,
                },
            )
        return (
            TipoLineaBaseComparativa.BENCHMARK_CORPORATIVO_TRAXION_2025,
            {
                "puntaje": 64.0,
                "unidades": unidades_despues + 1,
                "ocupacion": 66.0,
                "km_total": round(km_despues * 1.13, 2),
                "km_vacio": round(km_vacio_despues * 1.16, 2),
                "intensidad_carbono": self._configuracion.benchmark_carbono_gco2e_pax_km,
            },
        )

    def _construir_metricas_operacion(
        self,
        rutas: list[PlanRuta],
        antes: dict[str, float | int],
        puntaje_despues: float,
        ocupacion_despues: float,
        reglas_blandas: ReglasBlandas,
    ) -> MetricasOperacion:
        total = len(rutas)
        otif_ok = sum(
            1
            for r in rutas
            if r.holgura_llegada_lograda_minutos >= reglas_blandas.holgura_llegada_minutos
        )
        adoptadas = sum(
            1
            for r in rutas
            if r.estado_aprobacion in (EstadoAprobacionRuta.APROBADA, EstadoAprobacionRuta.AJUSTADA)
        )
        return MetricasOperacion(
            puntaje_estandarizacion_antes=round(float(antes["puntaje"]), 2),
            puntaje_estandarizacion_despues=round(puntaje_despues, 2),
            unidades_requeridas_antes=int(antes["unidades"]),
            unidades_requeridas_despues=total,
            ocupacion_promedio_pct_antes=round(float(antes["ocupacion"]), 2),
            ocupacion_promedio_pct_despues=round(ocupacion_despues, 2),
            rutas_debajo_65_pct_despues=sum(1 for r in rutas if r.ocupacion_pct < 65.0),
            puntualidad_otif_pct=round((otif_ok / total) * 100.0, 2),
            tasa_adopcion_pct=round((adoptadas / total) * 100.0, 2),
        )

    def _construir_metricas_personas(
        self,
        rutas: list[PlanRuta],
        reglas_blandas: ReglasBlandas,
    ) -> MetricasPersonas:
        total_rutas = len(rutas)
        nom_ok = sum(1 for r in rutas if r.validacion_nom087.cumple)
        total_pax = sum(r.pasajeros_asignados for r in rutas)
        pax_radio_ok = 0
        for ruta in rutas:
            for parada in ruta.paradas:
                if parada.caminata_maxima_pasajero_m <= reglas_blandas.radio_maximo_caminata_metros:
                    pax_radio_ok += parada.cantidad_pasajeros_abordando
        tiempos = [r.tiempo_maximo_pasajero_a_bordo_minutos for r in rutas]
        return MetricasPersonas(
            cumplimiento_nom087_lft_pct=round((nom_ok / total_rutas) * 100.0, 2),
            cumplimiento_radio_caminata_pct=round(
                (pax_radio_ok / total_pax) * 100.0 if total_pax else 100.0,
                2,
            ),
            tiempo_promedio_a_bordo_minutos=round(sum(tiempos) / total_rutas, 1),
            tiempo_maximo_a_bordo_minutos=max(tiempos),
        )

    def _construir_metricas_planeta(
        self,
        rutas: list[PlanRuta],
        intensidad_antes: float,
        intensidad_despues: float,
        litros_mensuales: float,
    ) -> MetricasPlanetaAsg:
        reduccion_pct = (
            round(((intensidad_antes - intensidad_despues) / intensidad_antes) * 100.0, 2)
            if intensidad_antes > 0
            else 0.0
        )
        kg_co2_mensuales = round(
            litros_mensuales * self._configuracion.factor_emision_diesel_kg_co2e_litro,
            2,
        )
        tco2_anuales = round((kg_co2_mensuales * 12.0) / 1000.0, 3)
        ev_ids = [ruta.ruta_id for ruta in rutas if ruta.candidata_ev]
        return MetricasPlanetaAsg(
            intensidad_carbono_antes_gco2e_pax_km=round(intensidad_antes, 2),
            intensidad_carbono_despues_gco2e_pax_km=round(intensidad_despues, 2),
            reduccion_intensidad_carbono_pct=reduccion_pct,
            emisiones_evitadas_mensuales_kgco2e=kg_co2_mensuales,
            emisiones_evitadas_anuales_tco2e=tco2_anuales,
            cantidad_rutas_candidatas_ev=len(ev_ids),
            deteccion_rutas_ev_pct=round((len(ev_ids) / len(rutas)) * 100.0, 2),
            ids_rutas_candidatas_ev=ev_ids,
        )

    def _construir_impacto_social(
        self,
        plantilla: PlantillaEstandar,
        rutas: list[PlanRuta],
        km_totales: float,
    ) -> MetricasImpactoSocial | None:
        if plantilla.modo_objetivo != ModoObjetivo.MAXIMIZAR_BENEFICIARIOS:
            return None
        beneficiarios = sum(r.pasajeros_asignados for r in rutas)
        return MetricasImpactoSocial(
            beneficiarios_atendidos=beneficiarios,
            km_donados_utilizados=round(km_totales, 2),
            beneficiarios_por_km_donado=round(beneficiarios / max(1.0, km_totales), 2),
        )
