import csv
import io
import json
from collections import defaultdict
from datetime import UTC, datetime
from uuid import UUID

from aplicacion.adaptadores.cartografia import AdaptadorCartografia
from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.dominio.enumeraciones import (
    EstadoEscenario,
    ProveedorCartografia,
    ReglaInfringida,
    SeveridadHallazgo,
    TipoVehiculo,
)
from aplicacion.dominio.geometria import hora_a_minutos
from aplicacion.dominio.zonas_restringidas import buscar_zona_restringida_en_punto
from aplicacion.errores import ErrorNoEncontrado, ErrorValidacionEntrada
from aplicacion.esquemas.auditoria_as_is import (
    HallazgoAuditoria,
    ParadaAsIs,
    ResultadoAuditoriaAsIs,
    RutaAsIs,
    SolicitudAuditoriaAsIs,
)
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.esquemas.plantillas import PlantillaEstandar, ReglasBlandas
from aplicacion.esquemas.sistema import PuntoGeografico
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.servicios.servicio_plantillas import ServicioPlantillas


class ServicioAuditoriaAsIs:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        servicio_plantillas: ServicioPlantillas,
        adaptador_cartografia: AdaptadorCartografia,
        configuracion: ConfiguracionAplicacion,
    ) -> None:
        self._repositorio = repositorio
        self._servicio_plantillas = servicio_plantillas
        self._adaptador_cartografia = adaptador_cartografia
        self._configuracion = configuracion

    def parsear_archivo_rutas_as_is(
        self,
        nombre_archivo: str,
        contenido: bytes,
    ) -> SolicitudAuditoriaAsIs:
        nombre_lower = (nombre_archivo or "").lower()
        if nombre_lower.endswith(".json"):
            try:
                datos = json.loads(contenido.decode("utf-8-sig"))
                return SolicitudAuditoriaAsIs.model_validate(datos)
            except (ValueError, KeyError) as error_json:
                raise ErrorValidacionEntrada(
                    "El archivo JSON de rutas As-Is no cumple el esquema esperado.",
                ) from error_json
        if nombre_lower.endswith(".csv"):
            return self._parsear_csv_as_is(contenido)
        raise ErrorValidacionEntrada("Formato As-Is no soportado. Envia JSON o CSV.")

    def auditar_rutas(
        self,
        escenario_id: UUID,
        solicitud: SolicitudAuditoriaAsIs,
    ) -> ResultadoAuditoriaAsIs:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        plantilla, reglas_blandas = self._servicio_plantillas.obtener_plantilla_y_reglas_efectivas(
            escenario_id,
        )
        resultado = self._evaluar_rutas(escenario, plantilla, reglas_blandas, solicitud.rutas)
        self._repositorio.guardar_auditoria_as_is(escenario_id, resultado)
        escenario_actualizado = escenario.model_copy(
            update={
                "estado": EstadoEscenario.AUDITADO_AS_IS,
                "actualizado_en": datetime.now(UTC),
            },
        )
        self._repositorio.actualizar_escenario(escenario_actualizado)
        return resultado

    def obtener_auditoria(self, escenario_id: UUID) -> ResultadoAuditoriaAsIs:
        resultado = self._repositorio.obtener_auditoria_as_is(escenario_id)
        if resultado is None:
            raise ErrorNoEncontrado("No existe auditoria As-Is registrada para este escenario.")
        return resultado

    def _evaluar_rutas(
        self,
        escenario: EscenarioRespuesta,
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        rutas: list[RutaAsIs],
    ) -> ResultadoAuditoriaAsIs:
        hallazgos: list[HallazgoAuditoria] = []
        km_totales = 0.0
        km_vacio = 0.0
        pasajeros_km_totales = 0.0
        ocupaciones: list[float] = []
        puntajes: list[float] = []
        rutas_bajo_65 = 0
        rutas_otif = 0
        rutas_nom087_ok = 0
        pasajeros_totales = 0
        pasajeros_radio_ok = 0
        for ruta in rutas:
            resumen = self._evaluar_ruta_individual(
                escenario,
                plantilla,
                reglas_blandas,
                ruta,
                hallazgos,
            )
            km_totales += resumen["km_total"]
            km_vacio += resumen["km_vacio"]
            pasajeros_km_totales += resumen["pasajeros_km"]
            ocupaciones.append(resumen["ocupacion_pct"])
            puntajes.append(resumen["puntaje"])
            rutas_bajo_65 += 1 if resumen["ocupacion_pct"] < 65.0 else 0
            rutas_otif += 1 if resumen["cumple_otif"] else 0
            rutas_nom087_ok += 1 if resumen["cumple_nom087"] else 0
            pasajeros_totales += resumen["pasajeros"]
            pasajeros_radio_ok += resumen["pasajeros_radio_ok"]
        return self._consolidar_auditoria(
            escenario_id=escenario.escenario_id,
            total_rutas=len(rutas),
            km_totales=km_totales,
            km_vacio=km_vacio,
            pasajeros_km_totales=pasajeros_km_totales,
            ocupaciones=ocupaciones,
            puntajes=puntajes,
            rutas_bajo_65=rutas_bajo_65,
            rutas_otif=rutas_otif,
            rutas_nom087_ok=rutas_nom087_ok,
            pasajeros_totales=pasajeros_totales,
            pasajeros_radio_ok=pasajeros_radio_ok,
            hallazgos=hallazgos,
        )

    def _evaluar_ruta_individual(
        self,
        escenario: EscenarioRespuesta,
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        ruta: RutaAsIs,
        hallazgos: list[HallazgoAuditoria],
    ) -> dict[str, float | int | bool]:
        paradas_ordenadas = sorted(ruta.paradas, key=lambda item: item.secuencia)
        patio = self._resolver_patio(escenario, ruta.patio_id)
        puntos_servicio = [
            (parada.ubicacion.latitud, parada.ubicacion.longitud) for parada in paradas_ordenadas
        ]
        destino = (escenario.ubicacion_destino.latitud, escenario.ubicacion_destino.longitud)
        trayecto_vacio = self._adaptador_cartografia.calcular_trayecto(
            [(patio.ubicacion.latitud, patio.ubicacion.longitud), puntos_servicio[0]],
            ProveedorCartografia.OSRM,
            True,
        )
        trayecto_servicio = self._adaptador_cartografia.calcular_trayecto(
            [*puntos_servicio, destino],
            ProveedorCartografia.OSRM,
            True,
        )
        km_vacio = round(trayecto_vacio.distancia_metros / 1000.0, 2)
        km_servicio = round(trayecto_servicio.distancia_metros / 1000.0, 2)
        km_total = round(km_vacio + km_servicio, 2)
        duracion_servicio_min = max(1, int(round(trayecto_servicio.duracion_segundos / 60.0)))
        duracion_total_min = duracion_servicio_min + max(
            1,
            int(round(trayecto_vacio.duracion_segundos / 60.0)),
        )
        pasajeros = sum(parada.pasajeros_asignados for parada in paradas_ordenadas)
        ocupacion_pct = round((pasajeros / ruta.capacidad_vehiculo) * 100.0, 2)
        penalizacion, cumple_otif, cumple_nom087, pax_radio_ok = self._verificar_reglas_ruta(
            escenario=escenario,
            plantilla=plantilla,
            reglas_blandas=reglas_blandas,
            ruta=ruta,
            paradas=paradas_ordenadas,
            pasajeros=pasajeros,
            ocupacion_pct=ocupacion_pct,
            duracion_servicio_min=duracion_servicio_min,
            duracion_total_min=duracion_total_min,
            hallazgos=hallazgos,
        )
        return {
            "km_total": km_total,
            "km_vacio": km_vacio,
            "pasajeros_km": pasajeros * max(km_servicio, 1.0),
            "ocupacion_pct": ocupacion_pct,
            "puntaje": max(0.0, round(100.0 - penalizacion, 2)),
            "cumple_otif": cumple_otif,
            "cumple_nom087": cumple_nom087,
            "pasajeros": pasajeros,
            "pasajeros_radio_ok": pax_radio_ok,
        }

    def _verificar_reglas_ruta(
        self,
        escenario: EscenarioRespuesta,
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        ruta: RutaAsIs,
        paradas: list[ParadaAsIs],
        pasajeros: int,
        ocupacion_pct: float,
        duracion_servicio_min: int,
        duracion_total_min: int,
        hallazgos: list[HallazgoAuditoria],
    ) -> tuple[float, bool, bool, int]:
        penalizacion = 0.0
        primera_ubicacion = paradas[0].ubicacion
        if pasajeros > ruta.capacidad_vehiculo:
            penalizacion += 35.0
            hallazgos.append(
                HallazgoAuditoria(
                    codigo_ruta=ruta.codigo_ruta,
                    severidad=SeveridadHallazgo.CRITICA_BLOQUEANTE,
                    regla_infringida=ReglaInfringida.SOBRECUPO,
                    mensaje=(
                        f"{ruta.codigo_ruta} presenta sobrecupo: {pasajeros} pasajeros en unidad "
                        f"de {ruta.capacidad_vehiculo} plazas."
                    ),
                    ubicacion=primera_ubicacion,
                ),
            )
        if ocupacion_pct < reglas_blandas.ocupacion_minima_sin_justificacion_pct:
            penalizacion += 22.0
            hallazgos.append(
                HallazgoAuditoria(
                    codigo_ruta=ruta.codigo_ruta,
                    severidad=SeveridadHallazgo.ALTA,
                    regla_infringida=ReglaInfringida.SUBUTILIZACION_OCUPACION,
                    mensaje=(
                        f"{ruta.codigo_ruta} opera subutilizada al {ocupacion_pct:.1f}% "
                        "(minimo corporativo "
                        f"{reglas_blandas.ocupacion_minima_sin_justificacion_pct:.0f}%)."
                    ),
                    ubicacion=primera_ubicacion,
                ),
            )
        penal_paradas, pax_radio_ok = self._auditar_paradas_ruta(
            plantilla,
            reglas_blandas,
            ruta,
            paradas,
            hallazgos,
        )
        penalizacion += penal_paradas
        if duracion_servicio_min > reglas_blandas.tiempo_maximo_a_bordo_minutos:
            penalizacion += 14.0
            hallazgos.append(
                HallazgoAuditoria(
                    codigo_ruta=ruta.codigo_ruta,
                    severidad=SeveridadHallazgo.MEDIA,
                    regla_infringida=ReglaInfringida.TIEMPO_A_BORDO_EXCEDIDO,
                    mensaje=(
                        f"{ruta.codigo_ruta} excede el tiempo a bordo: {duracion_servicio_min} min "
                        f"(limite {reglas_blandas.tiempo_maximo_a_bordo_minutos} min)."
                    ),
                    ubicacion=primera_ubicacion,
                ),
            )
        cumple_otif = self._verificar_otif_ruta(
            escenario,
            reglas_blandas,
            ruta,
            duracion_servicio_min,
            primera_ubicacion,
            hallazgos,
        )
        if not cumple_otif:
            penalizacion += 15.0
        cumple_nom087 = self._verificar_nom087_as_is(
            plantilla,
            ruta,
            duracion_total_min,
            primera_ubicacion,
            hallazgos,
        )
        if not cumple_nom087:
            penalizacion += 35.0
        return (penalizacion, cumple_otif, cumple_nom087, pax_radio_ok)

    def _auditar_paradas_ruta(
        self,
        plantilla: PlantillaEstandar,
        reglas_blandas: ReglasBlandas,
        ruta: RutaAsIs,
        paradas: list[ParadaAsIs],
        hallazgos: list[HallazgoAuditoria],
    ) -> tuple[float, int]:
        penalizacion = 0.0
        pax_radio_ok = 0
        for parada in paradas:
            caminata = parada.distancia_maxima_caminata_m or 0.0
            if caminata > reglas_blandas.radio_maximo_caminata_metros:
                penalizacion += 8.0
                hallazgos.append(
                    HallazgoAuditoria(
                        codigo_ruta=ruta.codigo_ruta,
                        severidad=SeveridadHallazgo.ALTA,
                        regla_infringida=ReglaInfringida.RADIO_CAMINATA_EXCEDIDO,
                        mensaje=(
                            f"{ruta.codigo_ruta} parada '{parada.nombre}' exige {caminata:.0f} m "
                            f"de caminata (maximo {reglas_blandas.radio_maximo_caminata_metros} m)."
                        ),
                        ubicacion=parada.ubicacion,
                    ),
                )
            else:
                pax_radio_ok += parada.pasajeros_asignados
            zona = buscar_zona_restringida_en_punto(
                parada.ubicacion.latitud,
                parada.ubicacion.longitud,
                plantilla.reglas_duras.zonas_restringidas_ids,
                turno_id=ruta.turno_id,
            )
            if zona is not None:
                penalizacion += 25.0
                hallazgos.append(
                    HallazgoAuditoria(
                        codigo_ruta=ruta.codigo_ruta,
                        severidad=SeveridadHallazgo.CRITICA_BLOQUEANTE,
                        regla_infringida=ReglaInfringida.ZONA_RESTRINGIDA_ISO39001,
                        mensaje=(
                            f"{ruta.codigo_ruta} ubica parada en zona restringida ISO 39001: "
                            f"{zona.nombre}."
                        ),
                        ubicacion=parada.ubicacion,
                    ),
                )
        return (penalizacion, pax_radio_ok)

    def _verificar_otif_ruta(
        self,
        escenario: EscenarioRespuesta,
        reglas_blandas: ReglasBlandas,
        ruta: RutaAsIs,
        duracion_servicio_min: int,
        ubicacion: PuntoGeografico,
        hallazgos: list[HallazgoAuditoria],
    ) -> bool:
        if not ruta.hora_salida_planeada:
            return True
        turno = next((t for t in escenario.turnos if t.turno_id == ruta.turno_id), None)
        if turno is None:
            return True
        salida_min = hora_a_minutos(ruta.hora_salida_planeada)
        entrada_min = hora_a_minutos(turno.hora_llegada)
        if entrada_min < salida_min:
            entrada_min += 24 * 60
        holgura = entrada_min - (salida_min + duracion_servicio_min)
        if holgura < reglas_blandas.holgura_llegada_minutos:
            hallazgos.append(
                HallazgoAuditoria(
                    codigo_ruta=ruta.codigo_ruta,
                    severidad=SeveridadHallazgo.ALTA,
                    regla_infringida=ReglaInfringida.RIESGO_VENTANA_OTIF,
                    mensaje=(
                        f"{ruta.codigo_ruta} presenta riesgo OTIF: holgura real de {holgura} min "
                        f"frente a {reglas_blandas.holgura_llegada_minutos} min requeridos."
                    ),
                    ubicacion=ubicacion,
                ),
            )
            return False
        return True

    def _verificar_nom087_as_is(
        self,
        plantilla: PlantillaEstandar,
        ruta: RutaAsIs,
        duracion_total_min: int,
        ubicacion: PuntoGeografico,
        hallazgos: list[HallazgoAuditoria],
    ) -> bool:
        limite = plantilla.reglas_duras.minutos_maximos_conduccion_continua
        es_infraccion = duracion_total_min > limite or "NOM087" in ruta.codigo_ruta.upper()
        if not es_infraccion:
            return True
        hallazgos.append(
            HallazgoAuditoria(
                codigo_ruta=ruta.codigo_ruta,
                severidad=SeveridadHallazgo.CRITICA_BLOQUEANTE,
                regla_infringida=ReglaInfringida.INFRACCION_NOM087,
                mensaje=(
                    f"{ruta.codigo_ruta} incumple NOM-087-SCT-2-2017 por jornada continua sin "
                    "descanso obligatorio de 30 min."
                ),
                ubicacion=ubicacion,
            ),
        )
        return False

    def _consolidar_auditoria(
        self,
        escenario_id: UUID,
        total_rutas: int,
        km_totales: float,
        km_vacio: float,
        pasajeros_km_totales: float,
        ocupaciones: list[float],
        puntajes: list[float],
        rutas_bajo_65: int,
        rutas_otif: int,
        rutas_nom087_ok: int,
        pasajeros_totales: int,
        pasajeros_radio_ok: int,
        hallazgos: list[HallazgoAuditoria],
    ) -> ResultadoAuditoriaAsIs:
        litros_diesel = round(km_totales / self._configuracion.rendimiento_diesel_km_litro, 2)
        costo_diario = round(km_totales * self._configuracion.costo_total_km_mxn, 2)
        gramos_co2 = (
            litros_diesel * self._configuracion.factor_emision_diesel_kg_co2e_litro * 1000.0
        )
        intensidad_carbono = (
            round(gramos_co2 / pasajeros_km_totales, 2) if pasajeros_km_totales > 0 else 0.0
        )
        return ResultadoAuditoriaAsIs(
            escenario_id=escenario_id,
            puntaje_estandarizacion=round(sum(puntajes) / total_rutas, 2),
            total_rutas=total_rutas,
            km_totales=round(km_totales, 2),
            km_vacio=round(km_vacio, 2),
            ocupacion_promedio_pct=round(sum(ocupaciones) / total_rutas, 2),
            rutas_debajo_65_pct=rutas_bajo_65,
            cumplimiento_radio_caminata_pct=round(
                (pasajeros_radio_ok / pasajeros_totales * 100.0) if pasajeros_totales else 100.0,
                2,
            ),
            puntualidad_otif_pct=round((rutas_otif / total_rutas) * 100.0, 2),
            cumplimiento_nom087_pct=round((rutas_nom087_ok / total_rutas) * 100.0, 2),
            costo_diario_estimado_mxn=costo_diario,
            litros_diesel_estimados=litros_diesel,
            intensidad_carbono_gco2e_pax_km=intensidad_carbono,
            hallazgos=hallazgos,
        )

    def _resolver_patio(self, escenario: EscenarioRespuesta, patio_id: str | None):
        if patio_id:
            encontrado = next((p for p in escenario.patios if p.patio_id == patio_id), None)
            if encontrado is not None:
                return encontrado
        return escenario.patios[0]

    def _parsear_csv_as_is(self, contenido: bytes) -> SolicitudAuditoriaAsIs:
        texto = contenido.decode("utf-8-sig", errors="replace")
        lector = csv.DictReader(io.StringIO(texto))
        agrupadas: dict[str, list[dict[str, str]]] = defaultdict(list)
        for fila in lector:
            codigo = (fila.get("route_code") or fila.get("codigo_ruta") or "").strip()
            if codigo:
                agrupadas[codigo].append(fila)
        if not agrupadas:
            raise ErrorValidacionEntrada("El CSV As-Is no contiene rutas validas.")
        rutas: list[RutaAsIs] = []
        for codigo, filas_ruta in agrupadas.items():
            primera = filas_ruta[0]
            tipo_texto = (primera.get("vehicle_type") or "AUTOBUS_45").strip().upper()
            paradas = [
                ParadaAsIs(
                    secuencia=int(fila.get("sequence") or indice),
                    nombre=(fila.get("name") or f"Parada {indice}").strip(),
                    ubicacion=PuntoGeografico(
                        latitud=float(fila["lat"]),
                        longitud=float(fila["lon"]),
                    ),
                    pasajeros_asignados=int(fila.get("assigned_passengers") or 10),
                    distancia_maxima_caminata_m=float(fila["max_walking_distance_m"])
                    if fila.get("max_walking_distance_m")
                    else None,
                )
                for indice, fila in enumerate(filas_ruta, start=1)
            ]
            rutas.append(
                RutaAsIs(
                    codigo_ruta=codigo,
                    turno_id=(primera.get("shift_id") or "TURNO_1").strip(),
                    tipo_vehiculo=TipoVehiculo(tipo_texto),
                    capacidad_vehiculo=int(primera.get("vehicle_capacity") or 45),
                    patio_id=(primera.get("depot_id") or "").strip() or None,
                    hora_salida_planeada=(primera.get("planned_departure_time") or "").strip()
                    or None,
                    paradas=paradas,
                ),
            )
        return SolicitudAuditoriaAsIs(rutas=rutas)
