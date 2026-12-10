"""Pruebas del endpoint POST /api/v1/scenarios/{id}/agent/chat con el Caso Traxion Chalco.

El geocodificador se reemplaza por uno con transporte simulado: ninguna prueba sale a internet.
"""

from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from aplicacion.adaptadores.geocodificacion import AdaptadorGeocodificacion
from aplicacion.rutas.agente_copiloto import construir_servicio_agente
from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol
from pruebas.utilidades_caso_chalco import cargar_padron_chalco, crear_escenario_chalco
from pruebas.utilidades_geocodificacion import (
    COORDENADA_CHALCO,
    configuracion_geocodificacion_pruebas,
    transporte_con_respuesta,
)

DIRECCION_PRIVADA = "Calle Hidalgo 25, Chalco Centro"


def _instalar_agente(cliente_api: TestClient, transporte: httpx.BaseTransport) -> None:
    aplicacion = cliente_api.app
    aplicacion.state.servicio_agente_copiloto = construir_servicio_agente(
        aplicacion.state.contenedor,
        AdaptadorGeocodificacion(configuracion_geocodificacion_pruebas(), transporte),
    )


def _conversar(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_id: str,
    cuerpo: dict,
) -> dict:
    respuesta = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/agent/chat",
        json=cuerpo,
        headers=encabezados,
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


@pytest.fixture()
def encabezados(cliente_api: TestClient) -> dict[str, str]:
    _instalar_agente(cliente_api, transporte_con_respuesta([COORDENADA_CHALCO]))
    return obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")


@pytest.fixture()
def escenario_chalco(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    tmp_path: Path,
) -> str:
    escenario_id = crear_escenario_chalco(cliente_api, encabezados)
    cargar_padron_chalco(cliente_api, encabezados, escenario_id, tmp_path)
    return escenario_id


def test_agente_conversacion_completa_caso_chalco(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_chalco: str,
) -> None:
    inicio = _conversar(cliente_api, encabezados, escenario_chalco, {})
    assert inicio["agent_state"] == "FALTA_DATO_SERVICIO"
    assert inicio["missing_service_data"] == "PLANTILLA"
    assert "TPL-IND-01" in inicio["suggested_answers"]
    assert [p["row"] for p in inicio["pending_items"]] == [51, 52, 53]
    assert inicio["ready_to_optimize"] is False

    plantilla = _conversar(
        cliente_api,
        encabezados,
        escenario_chalco,
        {"action": {"type": "ANSWER_SERVICE_QUESTION", "value": "TPL-IND-01"}},
    )
    assert plantilla["missing_service_data"] == "PRIORIDAD"
    assert plantilla["suggested_answers"] == ["Menos costo", "Menos tiempo a bordo"]

    prioridad = _conversar(
        cliente_api, encabezados, escenario_chalco, {"message": "prefiero menos costo"}
    )
    assert prioridad["intent"] == "RESPONDER_DATO_SERVICIO"
    assert prioridad["agent_state"] == "FALTA_UBICACION"
    assert prioridad["options"] == ["PROVIDE_ADDRESS", "USE_NEIGHBORHOOD", "EXCLUDE"]
    assert "Chalco Centro" in prioridad["assistant_message"]

    colonia = _conversar(cliente_api, encabezados, escenario_chalco, {"message": "usa la colonia"})
    assert colonia["intent"] == "USAR_COLONIA"
    assert colonia["confidence"] >= 0.6
    assert colonia["risk_flags"] == [{"row": 51, "type": "UBICACION_APROXIMADA"}]
    assert [p["row"] for p in colonia["pending_items"]] == [52, 53]
    assert colonia["options"] == ["PROVIDE_ADDRESS", "EXCLUDE"]

    direccion = _conversar(
        cliente_api,
        encabezados,
        escenario_chalco,
        {"action": {"type": "PROVIDE_ADDRESS", "row": 52, "value": DIRECCION_PRIVADA}},
    )
    assert [p["row"] for p in direccion["pending_items"]] == [53]
    assert "Hidalgo" not in str(direccion)

    excluir = _conversar(
        cliente_api, encabezados, escenario_chalco, {"message": "sácalo de la lista"}
    )
    assert excluir["intent"] == "EXCLUIR_REGISTRO"
    assert excluir["agent_state"] == "LISTO_PARA_OPTIMIZAR"
    assert excluir["ready_to_optimize"] is True
    assert excluir["pending_items"] == []
    assert [p["row"] for p in excluir["excluded_items"]] == [53]
    assert "51 pasajeros" in excluir["assistant_message"]
    assert excluir["llm_used"] is False
    assert excluir["pii_sent_to_llm"] is False

    optimizacion = cliente_api.post(
        "/api/v1/optimize-routes",
        json={"scenario_id": escenario_chalco, "cartography_provider": "OSRM"},
        headers=encabezados,
    )
    assert optimizacion.status_code == 200
    rutas = optimizacion.json()["routes"]
    assert sum(ruta["assigned_passengers"] for ruta in rutas) == 51


def test_agente_direccion_en_texto_libre_con_fila(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_chalco: str,
) -> None:
    respuesta = _conversar(
        cliente_api,
        encabezados,
        escenario_chalco,
        {"message": "fila 52: vive en Calle Hidalgo 25, Chalco Centro"},
    )

    assert respuesta["intent"] == "DAR_DIRECCION"
    assert [p["row"] for p in respuesta["pending_items"]] == [51, 53]
    assert "Hidalgo" not in respuesta["assistant_message"]


def test_agente_pide_aclaracion_si_no_entiende(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_chalco: str,
) -> None:
    respuesta = _conversar(
        cliente_api, encabezados, escenario_chalco, {"message": "la tienda de la esquina"}
    )

    assert respuesta["intent"] == "DESCONOCIDA"
    assert respuesta["confidence"] == 0.0
    assert "No estoy seguro" in respuesta["assistant_message"]
    assert respuesta["options"] == ["ANSWER_SERVICE_QUESTION"]
    assert [p["row"] for p in respuesta["pending_items"]] == [51, 52, 53]


def test_agente_colonia_sin_referencia_responde_en_el_chat(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_chalco: str,
) -> None:
    respuesta = _conversar(
        cliente_api,
        encabezados,
        escenario_chalco,
        {"action": {"type": "USE_NEIGHBORHOOD", "row": 52}},
    )

    assert "no trae una colonia de referencia" in respuesta["assistant_message"]
    assert [p["row"] for p in respuesta["pending_items"]] == [51, 52, 53]


def test_agente_sin_padron_pide_cargarlo(
    cliente_api: TestClient,
    encabezados: dict[str, str],
) -> None:
    escenario_id = crear_escenario_chalco(cliente_api, encabezados)
    _conversar(cliente_api, encabezados, escenario_id, {"message": "TPL-IND-01"})
    _conversar(cliente_api, encabezados, escenario_id, {"message": "menos tiempo a bordo"})

    respuesta = _conversar(cliente_api, encabezados, escenario_id, {"message": "¿qué falta?"})

    assert respuesta["intent"] == "PREGUNTAR_ESTADO"
    assert respuesta["missing_service_data"] == "PADRON"
    assert respuesta["ready_to_optimize"] is False


def test_agente_saludo_usa_plantilla_local(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_chalco: str,
) -> None:
    respuesta = _conversar(cliente_api, encabezados, escenario_chalco, {"message": "hola"})

    assert respuesta["intent"] == "SALUDO"
    assert "Agente Copiloto" in respuesta["assistant_message"]
    assert respuesta["llm_used"] is False


def test_agente_rechaza_rol_sin_permiso(
    cliente_api: TestClient,
    escenario_chalco: str,
) -> None:
    encabezados_cso = obtener_encabezados_rol(cliente_api, "COMERCIAL_CSO", "cso.demo")

    respuesta = cliente_api.post(
        f"/api/v1/scenarios/{escenario_chalco}/agent/chat",
        json={},
        headers=encabezados_cso,
    )

    assert respuesta.status_code == 403


def test_agente_escenario_inexistente_devuelve_404(
    cliente_api: TestClient,
    encabezados: dict[str, str],
) -> None:
    respuesta = cliente_api.post(
        f"/api/v1/scenarios/{uuid4()}/agent/chat",
        json={},
        headers=encabezados,
    )

    assert respuesta.status_code == 404


def test_agente_valida_contrato_de_entrada(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_chalco: str,
) -> None:
    mensaje_largo = cliente_api.post(
        f"/api/v1/scenarios/{escenario_chalco}/agent/chat",
        json={"message": "x" * 501},
        headers=encabezados,
    )
    accion_invalida = cliente_api.post(
        f"/api/v1/scenarios/{escenario_chalco}/agent/chat",
        json={"action": {"type": "BORRAR_TODO"}},
        headers=encabezados,
    )

    assert mensaje_largo.status_code == 422
    assert accion_invalida.status_code == 422
