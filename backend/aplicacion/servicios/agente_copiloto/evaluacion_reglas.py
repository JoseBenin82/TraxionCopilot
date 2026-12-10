from collections.abc import Callable, Sequence

from aplicacion.errores import ErrorInfactibilidad
from aplicacion.esquemas.agente_copiloto import AlertaRegla, ReglaPlantilla, Semaforo, TipoRegla
from aplicacion.esquemas.optimizacion import PlanRuta
from aplicacion.esquemas.plantillas import ReglasBlandas

SEMAFORO_POR_TIPO_REGLA: dict[TipoRegla, Semaforo] = {
    TipoRegla.DURA: Semaforo.ROJO,
    TipoRegla.BLANDA: Semaforo.AMARILLO,
}
SUFIJO_POR_TIPO_REGLA: dict[TipoRegla, str] = {
    TipoRegla.DURA: "Regla dura: bloquea la publicación de la ruta.",
    TipoRegla.BLANDA: "Regla blanda: requiere excepción aprobada por un SUPERVISOR.",
}


def _crear_alerta(
    ruta_id: str | None,
    regla: ReglaPlantilla,
    tipo_regla: TipoRegla,
    valor_obtenido: float | None,
    limite: float | None,
    descripcion: str,
) -> AlertaRegla:
    return AlertaRegla(
        ruta_id=ruta_id,
        regla=regla,
        tipo_regla=tipo_regla,
        semaforo=SEMAFORO_POR_TIPO_REGLA[tipo_regla],
        valor_obtenido=valor_obtenido,
        limite=limite,
        mensaje=f"{descripcion} {SUFIJO_POR_TIPO_REGLA[tipo_regla]}",
        requiere_excepcion_supervisor=tipo_regla == TipoRegla.BLANDA,
    )


def _revisar_tiempo_a_bordo(ruta: PlanRuta, reglas: ReglasBlandas) -> AlertaRegla | None:
    obtenido = ruta.tiempo_maximo_pasajero_a_bordo_minutos
    limite = reglas.tiempo_maximo_a_bordo_minutos
    if obtenido <= limite:
        return None
    return _crear_alerta(
        ruta.ruta_id,
        ReglaPlantilla.TIEMPO_MAXIMO_A_BORDO,
        TipoRegla.BLANDA,
        obtenido,
        limite,
        f"{ruta.ruta_id}: el tiempo a bordo es de {obtenido} min y el máximo es {limite} min.",
    )


def _revisar_ocupacion(ruta: PlanRuta, reglas: ReglasBlandas) -> AlertaRegla | None:
    obtenido = ruta.ocupacion_pct
    limite = reglas.ocupacion_minima_sin_justificacion_pct
    if obtenido >= limite:
        return None
    return _crear_alerta(
        ruta.ruta_id,
        ReglaPlantilla.OCUPACION_MINIMA,
        TipoRegla.BLANDA,
        obtenido,
        limite,
        f"{ruta.ruta_id}: la ocupación es de {obtenido:.1f}% y el mínimo sin justificación "
        f"es {limite:.0f}%.",
    )


def _revisar_caminata(ruta: PlanRuta, reglas: ReglasBlandas) -> AlertaRegla | None:
    obtenido = max((p.caminata_maxima_pasajero_m for p in ruta.paradas), default=0.0)
    limite = reglas.radio_maximo_caminata_metros
    if obtenido <= limite:
        return None
    return _crear_alerta(
        ruta.ruta_id,
        ReglaPlantilla.CAMINATA_MAXIMA,
        TipoRegla.BLANDA,
        round(obtenido, 1),
        limite,
        f"{ruta.ruta_id}: un pasajero camina {obtenido:.0f} m hasta su parada y el máximo "
        f"es {limite} m.",
    )


def _revisar_holgura_llegada(ruta: PlanRuta, reglas: ReglasBlandas) -> AlertaRegla | None:
    obtenido = ruta.holgura_llegada_lograda_minutos
    limite = reglas.holgura_llegada_minutos
    if obtenido >= limite:
        return None
    return _crear_alerta(
        ruta.ruta_id,
        ReglaPlantilla.HOLGURA_LLEGADA,
        TipoRegla.BLANDA,
        obtenido,
        limite,
        f"{ruta.ruta_id}: llega {obtenido} min antes de la entrada y la plantilla pide "
        f"{limite} min de holgura.",
    )


def _revisar_sobrecupo(ruta: PlanRuta, _reglas: ReglasBlandas) -> AlertaRegla | None:
    if ruta.pasajeros_asignados <= ruta.capacidad_vehiculo:
        return None
    return _crear_alerta(
        ruta.ruta_id,
        ReglaPlantilla.CERO_SOBRECUPO,
        TipoRegla.DURA,
        ruta.pasajeros_asignados,
        ruta.capacidad_vehiculo,
        f"{ruta.ruta_id}: lleva {ruta.pasajeros_asignados} pasajeros en una unidad de "
        f"{ruta.capacidad_vehiculo} lugares.",
    )


def _revisar_nom087(ruta: PlanRuta, _reglas: ReglasBlandas) -> AlertaRegla | None:
    validacion = ruta.validacion_nom087
    if validacion.cumple:
        return None
    return _crear_alerta(
        ruta.ruta_id,
        ReglaPlantilla.CONDUCCION_CONTINUA_NOM087,
        TipoRegla.DURA,
        validacion.minutos_conduccion_continua,
        None,
        f"{ruta.ruta_id}: excede la conducción continua permitida por la NOM-087 "
        f"({validacion.minutos_conduccion_continua} min).",
    )


REVISORES_REGLAS: tuple[Callable[[PlanRuta, ReglasBlandas], AlertaRegla | None], ...] = (
    _revisar_sobrecupo,
    _revisar_nom087,
    _revisar_tiempo_a_bordo,
    _revisar_holgura_llegada,
    _revisar_ocupacion,
    _revisar_caminata,
)


def evaluar_alertas_ruta(ruta: PlanRuta, reglas: ReglasBlandas) -> list[AlertaRegla]:
    alertas = (revisor(ruta, reglas) for revisor in REVISORES_REGLAS)
    return [alerta for alerta in alertas if alerta is not None]


def evaluar_cumplimiento_rutas(
    rutas: Sequence[PlanRuta],
    reglas: ReglasBlandas,
) -> list[AlertaRegla]:
    return [alerta for ruta in rutas for alerta in evaluar_alertas_ruta(ruta, reglas)]


def alerta_por_infactibilidad(error: ErrorInfactibilidad) -> AlertaRegla:
    return _crear_alerta(
        None,
        ReglaPlantilla.OPTIMIZACION_INFACTIBLE,
        TipoRegla.DURA,
        None,
        None,
        f"El motor no encontró una solución que cumpla las reglas: {error.mensaje} "
        f"Causa: {error.restriccion_causante}",
    )


def calcular_semaforo(alertas: Sequence[AlertaRegla]) -> Semaforo:
    semaforos = {alerta.semaforo for alerta in alertas}
    if Semaforo.ROJO in semaforos:
        return Semaforo.ROJO
    if Semaforo.AMARILLO in semaforos:
        return Semaforo.AMARILLO
    return Semaforo.VERDE
