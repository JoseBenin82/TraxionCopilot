from aplicacion.dominio.enumeraciones import TipoLineaBaseComparativa
from aplicacion.esquemas.impacto_exportacion import MetricasImpactoSocial, TableroImpacto

MENSAJE_SIN_RUTAS_IMPACTO = (
    "Todavía no hay rutas optimizadas vigentes. Cuando optimices, te doy costos, ahorro, "
    "CO2 y KPIs del tablero de impacto."
)
DESCRIPCION_LINEA_BASE: dict[TipoLineaBaseComparativa, str] = {
    TipoLineaBaseComparativa.AUDITORIA_AS_IS: "la auditoría de las rutas actuales (as-is)",
    TipoLineaBaseComparativa.BENCHMARK_CORPORATIVO_TRAXION_2025: (
        "el benchmark corporativo del Informe Integrado Traxión 2025"
    ),
}


def _dinero(valor: float) -> str:
    return f"${valor:,.0f} MXN"


def _numero(valor: float) -> str:
    return f"{valor:,.1f}"


def _linea_finanzas(tablero: TableroImpacto) -> str:
    finanzas = tablero.finanzas
    return (
        f"- Finanzas: ahorro estimado de {_dinero(finanzas.ahorro_costo_total_mensual_mxn)} "
        f"al mes ({_numero(finanzas.reduccion_costo_directo_pct)}% menos costo directo), "
        f"{_numero(finanzas.km_totales_evitados_diarios)} km evitados al día y "
        f"{_numero(finanzas.litros_diesel_ahorrados_mensuales)} litros de diésel menos al mes."
    )


def _linea_operacion(tablero: TableroImpacto) -> str:
    operacion = tablero.operacion
    return (
        f"- Operación: unidades de {operacion.unidades_requeridas_antes} a "
        f"{operacion.unidades_requeridas_despues}; ocupación promedio de "
        f"{_numero(operacion.ocupacion_promedio_pct_antes)}% a "
        f"{_numero(operacion.ocupacion_promedio_pct_despues)}%; puntaje de estandarización de "
        f"{_numero(operacion.puntaje_estandarizacion_antes)} a "
        f"{_numero(operacion.puntaje_estandarizacion_despues)}."
    )


def _linea_personas(tablero: TableroImpacto) -> str:
    personas = tablero.personas
    return (
        f"- Personas: cumplimiento NOM-087/LFT de {_numero(personas.cumplimiento_nom087_lft_pct)}%,"
        f" radio de caminata cumplido en {_numero(personas.cumplimiento_radio_caminata_pct)}%,"
        f" tiempo a bordo promedio de {_numero(personas.tiempo_promedio_a_bordo_minutos)} min"
        f" y máximo de {personas.tiempo_maximo_a_bordo_minutos} min."
    )


def _linea_planeta(tablero: TableroImpacto) -> str:
    planeta = tablero.planeta_asg
    return (
        f"- Planeta (ASG): {_numero(planeta.emisiones_evitadas_mensuales_kgco2e)} kg CO2e "
        f"evitados al mes ({_numero(planeta.emisiones_evitadas_anuales_tco2e)} t al año); "
        f"intensidad de carbono de {_numero(planeta.intensidad_carbono_antes_gco2e_pax_km)} a "
        f"{_numero(planeta.intensidad_carbono_despues_gco2e_pax_km)} gCO2e por pasajero-km; "
        f"{planeta.cantidad_rutas_candidatas_ev} ruta(s) candidata(s) a unidad eléctrica."
    )


def _linea_social(social: MetricasImpactoSocial | None) -> str | None:
    if social is None:
        return None
    return (
        f"- Impacto social: {social.beneficiarios_atendidos} beneficiarios con "
        f"{_numero(social.km_donados_utilizados)} km donados."
    )


def redactar_impacto(tablero: TableroImpacto) -> str:
    linea_base = DESCRIPCION_LINEA_BASE[tablero.tipo_linea_base_comparativa]
    lineas = [
        "Indicadores del tablero de impacto, calculados por el motor (sin el LLM) "
        f"y comparados contra {linea_base}:",
        _linea_finanzas(tablero),
        _linea_operacion(tablero),
        _linea_personas(tablero),
        _linea_planeta(tablero),
        _linea_social(tablero.impacto_social),
    ]
    return "\n".join(linea for linea in lineas if linea)
