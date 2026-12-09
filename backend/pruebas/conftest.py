import pytest
from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.principal import crear_aplicacion
from aplicacion.repositorios.repositorio_memoria import RepositorioMemoria
from fastapi.testclient import TestClient


@pytest.fixture()
def configuracion_pruebas() -> ConfiguracionAplicacion:
    return ConfiguracionAplicacion(
        NOMBRE_APLICACION="TraxCopilot API Pruebas",
        VERSION_APLICACION="1.0.0-mvp-trl5",
        ENTORNO_APLICACION="pruebas",
        ORIGENES_CORS="http://localhost:5173",
        URL_BASE_DATOS="postgresql+psycopg://pruebas:pruebas@localhost:5432/traxcopilot_pruebas",
        SECRETO_JWT="secreto-jwt-pruebas-determinista-traxcopilot-2026",
        PROVEEDOR_LLM="local",
        TIEMPO_ESPERA_CARTOGRAFIA_SEGUNDOS=1.0,
        URL_MOTOR_OSRM="http://127.0.0.1:9",
    )


@pytest.fixture()
def cliente_api(configuracion_pruebas: ConfiguracionAplicacion) -> TestClient:
    repositorio = RepositorioMemoria()
    aplicacion = crear_aplicacion(
        configuracion_inyectada=configuracion_pruebas,
        repositorio_inyectado=repositorio,
    )
    with TestClient(aplicacion) as cliente:
        yield cliente


def obtener_encabezados_rol(cliente_api: TestClient, rol: str, actor_id: str) -> dict[str, str]:
    respuesta = cliente_api.post(
        "/api/v1/auth/token",
        json={"actor_id": actor_id, "role": rol},
    )
    assert respuesta.status_code == 200
    token = respuesta.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
