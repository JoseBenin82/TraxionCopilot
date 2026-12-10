"""Pruebas del Agente Copiloto conversacional (AG-01 a AG-08).

Siguen el patron de conftest.py: RepositorioMemoria, PROVEEDOR_LLM=local y sin red.
"""

from dataclasses import replace
from pathlib import Path
from uuid import UUID

import pytest
from aplicacion.esquemas.agente_copiloto import (
    DatoServicio,
    EstadoAgente,
    PrioridadServicio,
    RegistroPendiente,
)
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.repositorios.interfaz import FilaErrorDemanda
from aplicacion.servicios.agente_copiloto.cuestionario_servicio import (
    ContextoServicio,
    construir_contexto_servicio,
    interpretar_prioridad,
    normalizar_hora_entrada,
)
from aplicacion.servicios.agente_copiloto.estado_agente import (
    evaluar_estado_agente,
    puede_optimizar,
)
from aplicacion.servicios.agente_copiloto.registros_pendientes import (
    detectar_registros_pendientes,
)
from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol
from pruebas.utilidades_caso_chalco import (
    asignar_plantilla_industrial,
    cargar_padron_chalco,
    crear_escenario_chalco,
)

TURNO_CHALCO = "TURNO_MATUTINO"
MOTIVO_SIN_COORDENADAS = "Coordenadas faltantes o no numericas."

CONTEXTO_COMPLETO = ContextoServicio(
    plantilla_id="TPL-IND-01",
    nombre_destino="Planta Cuautitlan Izcalli (ficticia)",
    horas_entrada=("06:00",),
    asientos_disponibles=140,
    prioridad=PrioridadServicio.MENOS_COSTO,
    registros_padron=52,
)

PENDIENTE_EJEMPLO = RegistroPendiente(numero_fila=51, motivo=MOTIVO_SIN_COORDENADAS)


def _fila_error(numero_fila: int, contenido_sanitizado: str) -> FilaErrorDemanda:
    return FilaErrorDemanda(
        numero_fila=numero_fila,
        motivo=MOTIVO_SIN_COORDENADAS,
        contenido_sanitizado=contenido_sanitizado,
    )


def _obtener_escenario(cliente_api: TestClient, escenario_id: str) -> EscenarioRespuesta:
    contenedor = cliente_api.app.state.contenedor
    return contenedor.repositorio.obtener_escenario(UUID(escenario_id))


def test_ag01_detecta_tres_registros_incompletos_de_chalco(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    escenario_id = crear_escenario_chalco(cliente_api, encabezados)
    cargar_padron_chalco(cliente_api, encabezados, escenario_id, tmp_path)
    repositorio = cliente_api.app.state.contenedor.repositorio

    errores = repositorio.obtener_errores_demanda(UUID(escenario_id))
    pendientes = detectar_registros_pendientes(errores, [TURNO_CHALCO])

    assert [p.numero_fila for p in pendientes] == [51, 52, 53]
    assert [p.colonia_referencia for p in pendientes] == ["Chalco Centro", None, None]
    assert all(p.turno_id == TURNO_CHALCO for p in pendientes)
    assert all(p.motivo == MOTIVO_SIN_COORDENADAS for p in pendientes)


def test_ag01_colonia_fuera_de_catalogo_no_se_expone() -> None:
    errores = [_fila_error(7, "lat=,lon=,turno=TURNO_X,colonia=Calle Falsa 123 interior 4")]

    pendiente = detectar_registros_pendientes(errores, [TURNO_CHALCO])[0]

    assert pendiente.colonia_referencia is None
    assert pendiente.turno_id is None


def test_ag01_reconoce_colonia_sin_acentos_ni_mayusculas() -> None:
    errores = [_fila_error(9, "lat=,lon=,turno=turno_matutino,colonia=chalco CENTRO")]

    pendiente = detectar_registros_pendientes(errores, [TURNO_CHALCO])[0]

    assert pendiente.colonia_referencia == "Chalco Centro"
    assert pendiente.turno_id == TURNO_CHALCO


def test_ag01_tolera_formato_anterior_sin_turno_ni_colonia() -> None:
    errores = [_fila_error(12, "lat=pendiente,lon=pendiente"), _fila_error(3, "lat=,lon=")]

    pendientes = detectar_registros_pendientes(errores, [TURNO_CHALCO])

    assert [p.numero_fila for p in pendientes] == [3, 12]
    assert all(p.colonia_referencia is None and p.turno_id is None for p in pendientes)


def test_ag01_respuesta_serializa_con_alias_del_contrato() -> None:
    pendiente = RegistroPendiente(
        numero_fila=51,
        motivo=MOTIVO_SIN_COORDENADAS,
        colonia_referencia="Chalco Centro",
    )

    assert pendiente.model_dump() == {
        "row": 51,
        "reason": MOTIVO_SIN_COORDENADAS,
        "shift_id": None,
        "neighborhood_hint": "Chalco Centro",
    }


def test_ag02_pregunta_primero_el_dato_faltante_mas_temprano() -> None:
    contexto = replace(CONTEXTO_COMPLETO, plantilla_id=None, prioridad=None)

    resultado = evaluar_estado_agente(contexto, [PENDIENTE_EJEMPLO])

    assert resultado.estado == EstadoAgente.FALTA_DATO_SERVICIO
    assert resultado.dato_faltante == DatoServicio.PLANTILLA
    assert "plantilla" in resultado.motivo
    assert not puede_optimizar(resultado)


@pytest.mark.parametrize(
    ("cambio", "dato_esperado"),
    [
        ({"nombre_destino": None}, DatoServicio.PLANTA_DESTINO),
        ({"horas_entrada": ()}, DatoServicio.HORA_ENTRADA),
        ({"asientos_disponibles": 0}, DatoServicio.FLOTA),
        ({"prioridad": None}, DatoServicio.PRIORIDAD),
        ({"registros_padron": 0}, DatoServicio.PADRON),
    ],
)
def test_ag02_detecta_cada_dato_faltante(cambio: dict, dato_esperado: DatoServicio) -> None:
    resultado = evaluar_estado_agente(replace(CONTEXTO_COMPLETO, **cambio), [])

    assert resultado.estado == EstadoAgente.FALTA_DATO_SERVICIO
    assert resultado.dato_faltante == dato_esperado


def test_ag02_con_servicio_completo_pasa_a_registros_pendientes() -> None:
    resultado = evaluar_estado_agente(CONTEXTO_COMPLETO, [PENDIENTE_EJEMPLO])

    assert resultado.estado == EstadoAgente.FALTA_UBICACION
    assert resultado.registros_pendientes == (PENDIENTE_EJEMPLO,)
    assert not puede_optimizar(resultado)


def test_ag02_sin_faltantes_queda_listo_para_optimizar() -> None:
    resultado = evaluar_estado_agente(CONTEXTO_COMPLETO, [])

    assert resultado.estado == EstadoAgente.LISTO_PARA_OPTIMIZAR
    assert puede_optimizar(resultado)


def test_ag02_no_repregunta_lo_que_ya_tiene_el_escenario_de_chalco(
    cliente_api: TestClient,
) -> None:
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    escenario_id = crear_escenario_chalco(cliente_api, encabezados)

    contexto = construir_contexto_servicio(_obtener_escenario(cliente_api, escenario_id), None, 52)
    assert contexto.horas_entrada == ("06:00",)
    assert contexto.asientos_disponibles == 4 * 15 + 2 * 40
    assert evaluar_estado_agente(contexto, []).dato_faltante == DatoServicio.PLANTILLA

    asignar_plantilla_industrial(cliente_api, encabezados, escenario_id)
    contexto = construir_contexto_servicio(_obtener_escenario(cliente_api, escenario_id), None, 52)
    assert evaluar_estado_agente(contexto, []).dato_faltante == DatoServicio.PRIORIDAD


@pytest.mark.parametrize(
    ("texto", "hora_esperada"),
    [
        ("6", "06:00"),
        ("la entrada es a las 6", "06:00"),
        ("06:00", "06:00"),
        ("6:30 pm", "18:30"),
        ("12 am", "00:00"),
        ("25", None),
        ("6:75", None),
        ("todavia no se", None),
    ],
)
def test_ag02_valida_hora_de_entrada(texto: str, hora_esperada: str | None) -> None:
    assert normalizar_hora_entrada(texto) == hora_esperada


@pytest.mark.parametrize(
    ("texto", "prioridad_esperada"),
    [
        ("menos costo", PrioridadServicio.MENOS_COSTO),
        ("lo mas barato posible", PrioridadServicio.MENOS_COSTO),
        ("menos tiempo a bordo", PrioridadServicio.MENOS_TIEMPO_A_BORDO),
        ("que lleguen rápido", PrioridadServicio.MENOS_TIEMPO_A_BORDO),
        ("costo y tiempo", None),
        ("no se", None),
    ],
)
def test_ag02_interpreta_prioridad(
    texto: str, prioridad_esperada: PrioridadServicio | None
) -> None:
    assert interpretar_prioridad(texto) == prioridad_esperada
