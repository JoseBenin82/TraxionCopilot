import importlib.util
import io
from pathlib import Path
from types import ModuleType

from fastapi.testclient import TestClient

CARPETA_DATOS = Path(__file__).resolve().parents[2] / "datos_demo"


def cargar_generador_chalco() -> ModuleType:
    ruta = CARPETA_DATOS / "generar_caso_traxion_chalco.py"
    especificacion = importlib.util.spec_from_file_location("generador_chalco", ruta)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


def crear_escenario_chalco(cliente_api: TestClient, encabezados: dict[str, str]) -> str:
    respuesta = cliente_api.post(
        "/api/v1/scenarios",
        json=cargar_generador_chalco().construir_escenario(),
        headers=encabezados,
    )
    assert respuesta.status_code == 201
    return respuesta.json()["scenario_id"]


def cargar_padron_chalco(
    cliente_api: TestClient,
    encabezados: dict[str, str],
    escenario_id: str,
    carpeta_temporal: Path,
) -> dict:
    ruta_csv = carpeta_temporal / "padron_chalco.csv"
    cargar_generador_chalco().generar_padron_csv(ruta_csv)
    respuesta = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/demand",
        files={"file": ("padron_chalco.csv", io.BytesIO(ruta_csv.read_bytes()), "text/csv")},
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
