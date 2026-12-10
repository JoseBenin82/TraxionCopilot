import io

from aplicacion.servicios.agente_copiloto.caso_traxion_chalco import (
    NOMBRE_ARCHIVO_PADRON,
    construir_escenario,
    generar_padron_csv_texto,
)
from fastapi.testclient import TestClient


def crear_escenario_chalco(cliente_api: TestClient, encabezados: dict[str, str]) -> str:
    respuesta = cliente_api.post(
        "/api/v1/scenarios",
        json=construir_escenario(),
        headers=encabezados,
    )
    assert respuesta.status_code == 201
    return respuesta.json()["scenario_id"]


def cargar_padron_chalco(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_id: str,
) -> dict:
    contenido = generar_padron_csv_texto().encode("utf-8")
    respuesta = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/demand",
        files={"file": (NOMBRE_ARCHIVO_PADRON, io.BytesIO(contenido), "text/csv")},
        data={"snap_to_road_node": "true"},
        headers=encabezados,
    )
    assert respuesta.status_code == 200
    return respuesta.json()


def asignar_plantilla_industrial(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_id: str,
) -> None:
    respuesta = cliente_api.put(
        f"/api/v1/scenarios/{escenario_id}/template",
        json={"template_id": "TPL-IND-01"},
        headers=encabezados,
    )
    assert respuesta.status_code == 200
