import httpx
from aplicacion.adaptadores.geocodificacion import AdaptadorGeocodificacion
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.rutas.agente_copiloto import construir_componentes_agente
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from fastapi.testclient import TestClient
from pruebas.utilidades_geocodificacion import configuracion_geocodificacion_pruebas

USUARIO_PLANEADOR = UsuarioAutenticado(
    actor_id="planeador.cdmx",
    rol=RolUsuario.PLANEADOR,
    nombre_mostrar="Planeador CDMX",
)


def instalar_agente(cliente_api: TestClient, transporte: httpx.BaseTransport) -> None:
    aplicacion = cliente_api.app
    aplicacion.state.componentes_agente_copiloto = construir_componentes_agente(
        aplicacion.state.contenedor,
        AdaptadorGeocodificacion(configuracion_geocodificacion_pruebas(), transporte),
    )


def conversar(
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
