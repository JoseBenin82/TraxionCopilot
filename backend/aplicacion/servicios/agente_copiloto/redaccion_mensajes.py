from collections.abc import Sequence
from dataclasses import dataclass

from aplicacion.esquemas.agente_copiloto import (
    AlertaRegla,
    DatoServicio,
    EstadoAgente,
    RegistroPendiente,
    TipoAccionAgente,
)
from aplicacion.esquemas.optimizacion import PlanRuta
from aplicacion.servicios.agente_copiloto.estado_agente import ResultadoAgente
from aplicacion.servicios.agente_copiloto.evaluacion_reglas import calcular_semaforo

RESPUESTAS_PRIORIDAD: tuple[str, ...] = ("Menos costo", "Menos tiempo a bordo")
MENSAJE_RUTAS_DESACTUALIZADAS = (
    "Las rutas guardadas no incluyen los últimos cambios del padrón; vuelve a optimizar."
)
MENSAJE_POR_QUE_SIN_RUTAS = (
    "Todavía no hay rutas optimizadas. Cuando las haya, te explico cómo quedó cada una y "
    "si alguna regla de la plantilla no se cumple."
)
CIERRE_ALERTAS = (
    "Las reglas blandas pueden aprobarse como excepción por un SUPERVISOR; las reglas duras "
    "bloquean la publicación hasta corregirse."
)


@dataclass(frozen=True)
class ResumenDemanda:
    total_pasajeros: int
    total_excluidos: int
    total_aproximados: int
    rutas_desactualizadas: bool = False


def _contar(cantidad: int, singular: str, plural: str) -> str:
    return f"{cantidad} {singular if cantidad == 1 else plural}"


def _redactar_falta_dato(resultado: ResultadoAgente, plantillas: Sequence[str]) -> str:
    if resultado.dato_faltante == DatoServicio.PLANTILLA and plantillas:
        return f"{resultado.motivo} Disponibles: {', '.join(plantillas)}."
    return resultado.motivo


def redactar_pregunta_registro(pendiente: RegistroPendiente) -> str:
    if pendiente.colonia_referencia:
        return (
            f"Trae la colonia de referencia {pendiente.colonia_referencia}. "
            "¿Escribes la dirección, uso las coordenadas aproximadas de la colonia o lo "
            "excluyo para el coordinador?"
        )
    return "No trae colonia de referencia. ¿Escribes la dirección o lo excluyo para el coordinador?"


def opciones_para_registro(pendiente: RegistroPendiente) -> list[TipoAccionAgente]:
    opciones = [TipoAccionAgente.DAR_DIRECCION]
    if pendiente.colonia_referencia:
        opciones.append(TipoAccionAgente.USAR_COLONIA)
    opciones.append(TipoAccionAgente.EXCLUIR)
    return opciones


def _introducir_pendientes(pendientes: Sequence[RegistroPendiente]) -> str:
    primero = pendientes[0]
    motivo = primero.motivo.rstrip(".")
    if len(pendientes) == 1:
        return f"Queda 1 registro sin ubicación válida, la fila {primero.numero_fila}: {motivo}."
    filas = ", ".join(str(pendiente.numero_fila) for pendiente in pendientes)
    return (
        f"Hay {len(pendientes)} registros sin ubicación válida (filas {filas}). "
        f"Empecemos con la fila {primero.numero_fila}: {motivo}."
    )


def _redactar_falta_ubicacion(pendientes: Sequence[RegistroPendiente]) -> str:
    return f"{_introducir_pendientes(pendientes)} {redactar_pregunta_registro(pendientes[0])}"


def _redactar_listo(resumen: ResumenDemanda) -> str:
    partes = [f"Todo listo para optimizar: {resumen.total_pasajeros} pasajeros con ubicación."]
    if resumen.total_excluidos:
        partes.append(
            _contar(resumen.total_excluidos, "registro queda", "registros quedan")
            + " para el coordinador."
        )
    if resumen.total_aproximados:
        partes.append(
            _contar(resumen.total_aproximados, "pasajero tiene", "pasajeros tienen")
            + " ubicación aproximada por colonia."
        )
    if resumen.rutas_desactualizadas:
        partes.append(MENSAJE_RUTAS_DESACTUALIZADAS)
    else:
        partes.append('Escribe "optimiza" cuando quieras que el motor arme las rutas.')
    return " ".join(partes)


def redactar_alertas(alertas: Sequence[AlertaRegla]) -> str:
    lineas = [f"- [{alerta.semaforo.value}] {alerta.mensaje}" for alerta in alertas]
    return "\n".join([*lineas, CIERRE_ALERTAS])


def _redactar_regla_no_cumplible(resultado: ResultadoAgente) -> str:
    semaforo = calcular_semaforo(resultado.alertas)
    encabezado = (
        f"Optimización lista: {_contar(resultado.total_rutas, 'ruta', 'rutas')}. "
        f"Semáforo {semaforo.value}: "
        f"{_contar(len(resultado.alertas), 'regla no se cumple', 'reglas no se cumplen')}."
    )
    return f"{encabezado}\n{redactar_alertas(resultado.alertas)}"


def _redactar_completo(resultado: ResultadoAgente) -> str:
    return (
        f"Optimización lista: {_contar(resultado.total_rutas, 'ruta', 'rutas')}. "
        "Semáforo VERDE: todas cumplen las reglas de la plantilla."
    )


def redactar_estado(
    resultado: ResultadoAgente,
    resumen: ResumenDemanda,
    plantillas: Sequence[str],
) -> str:
    if resultado.estado == EstadoAgente.FALTA_DATO_SERVICIO:
        return _redactar_falta_dato(resultado, plantillas)
    if resultado.estado == EstadoAgente.FALTA_UBICACION:
        return _redactar_falta_ubicacion(resultado.registros_pendientes)
    if resultado.estado == EstadoAgente.REGLA_NO_CUMPLIBLE:
        return _redactar_regla_no_cumplible(resultado)
    if resultado.estado == EstadoAgente.COMPLETO:
        return _redactar_completo(resultado)
    return _redactar_listo(resumen)


def describir_ruta(ruta: PlanRuta) -> str:
    return (
        f"- {ruta.ruta_id}: {ruta.tipo_vehiculo.value} con {ruta.pasajeros_asignados} de "
        f"{ruta.capacidad_vehiculo} lugares ({ruta.ocupacion_pct:.1f}%), "
        f"{_contar(len(ruta.paradas), 'parada', 'paradas')} y "
        f"{ruta.tiempo_maximo_pasajero_a_bordo_minutos} min a bordo como máximo."
    )


def redactar_explicacion_rutas(rutas: Sequence[PlanRuta]) -> str:
    if not rutas:
        return MENSAJE_POR_QUE_SIN_RUTAS
    lineas = [
        "El motor de optimización (OR-Tools, sin cálculo del LLM) armó estas rutas sin "
        "sobrecupo y con las reglas de la plantilla asignada:",
        *(describir_ruta(ruta) for ruta in rutas),
    ]
    return "\n".join(lineas)


def opciones_para(resultado: ResultadoAgente) -> list[TipoAccionAgente]:
    if resultado.estado == EstadoAgente.FALTA_DATO_SERVICIO:
        return [TipoAccionAgente.RESPONDER_DATO_SERVICIO]
    if resultado.estado != EstadoAgente.FALTA_UBICACION:
        return []
    return opciones_para_registro(resultado.registros_pendientes[0])


def respuestas_sugeridas_para(resultado: ResultadoAgente, plantillas: Sequence[str]) -> list[str]:
    if resultado.dato_faltante == DatoServicio.PLANTILLA:
        return list(plantillas)
    if resultado.dato_faltante == DatoServicio.PRIORIDAD:
        return list(RESPUESTAS_PRIORIDAD)
    return []
