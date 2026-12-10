"""Pruebas AG-03: resolver registros incompletos (direccion, colonia o excluir).

Nominatim se simula con httpx.MockTransport: ninguna prueba sale a internet.
"""

import logging
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import httpx
import pytest
from aplicacion.adaptadores.geocodificacion import (
    AdaptadorGeocodificacion,
    ConfiguracionGeocodificacion,
    FuenteGeocodificacion,
)
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.errores import ErrorNoEncontrado, ErrorValidacionEntrada
from aplicacion.esquemas.agente_copiloto import TipoRiesgo
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.repositorios.repositorio_memoria import RepositorioMemoria
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.seguridad.privacidad import DetectorPrivacidadArco
from aplicacion.servicios.agente_copiloto.resolucion_registros import (
    ServicioResolucionRegistros,
)
from aplicacion.servicios.agente_copiloto.sesion_agente import AlmacenSesionesAgente
from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol
from pruebas.utilidades_caso_chalco import cargar_padron_chalco, crear_escenario_chalco
from pydantic import ValidationError

URL_NOMINATIM_PRUEBAS = "http://nominatim.pruebas"
USER_AGENT_PRUEBAS = "TraxCopilot-Pruebas/1.0"
DIRECCION_PRIVADA = "Calle Hidalgo 25, Chalco Centro"
DIRECCION_SIN_COLONIA = "Calle Inexistente 999"
COORDENADA_CHALCO = {"lat": "19.2655", "lon": "-98.8960"}
COORDENADA_MONTERREY = {"lat": "25.6866", "lon": "-100.3161"}
USUARIO_PLANEADOR = UsuarioAutenticado(
    actor_id="planeador.cdmx",
    rol=RolUsuario.PLANEADOR,
    nombre_mostrar="Planeador CDMX",
)


@dataclass
class EntornoResolucion:
    servicio: ServicioResolucionRegistros
    repositorio: RepositorioMemoria
    escenario_id: UUID

    def escenario(self) -> EscenarioRespuesta:
        return self.repositorio.obtener_escenario(self.escenario_id)


def _configuracion(url: str = URL_NOMINATIM_PRUEBAS) -> ConfiguracionGeocodificacion:
    return ConfiguracionGeocodificacion(
        URL_NOMINATIM=url,
        USER_AGENT_GEOCODIFICACION=USER_AGENT_PRUEBAS,
        TIEMPO_ESPERA_GEOCODIFICACION_SEGUNDOS=1.0,
    )


def _transporte_con_respuesta(lugares: list[dict]) -> httpx.MockTransport:
    return httpx.MockTransport(NominatimSimulado(lugares))


def _transporte_sin_red() -> httpx.MockTransport:
    return httpx.MockTransport(_lanzar_error_conexion)


def _lanzar_error_conexion(solicitud: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("sin red", request=solicitud)


def _construir_entorno(
    cliente_api: TestClient,
    carpeta: Path,
    transporte: httpx.BaseTransport,
) -> EntornoResolucion:
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    escenario_id = crear_escenario_chalco(cliente_api, encabezados)
    cargar_padron_chalco(cliente_api, encabezados, escenario_id, carpeta)
    contenedor = cliente_api.app.state.contenedor
    servicio = ServicioResolucionRegistros(
        repositorio=contenedor.repositorio,
        detector_privacidad=DetectorPrivacidadArco(),
        servicio_gobernanza=contenedor.servicio_gobernanza,
        geocodificador=AdaptadorGeocodificacion(_configuracion(), transporte),
        almacen_sesiones=AlmacenSesionesAgente(),
    )
    return EntornoResolucion(servicio, contenedor.repositorio, UUID(escenario_id))


def _filas_pendientes(entorno: EntornoResolucion) -> list[int]:
    return [p.numero_fila for p in entorno.servicio.listar_pendientes(entorno.escenario())]


class NominatimSimulado:
    def __init__(self, lugares: list[dict]) -> None:
        self.solicitudes: list[httpx.Request] = []
        self._lugares = lugares

    def __call__(self, solicitud: httpx.Request) -> httpx.Response:
        self.solicitudes.append(solicitud)
        return httpx.Response(200, json=self._lugares)


def test_ag03_nominatim_recibe_user_agent_y_devuelve_coordenada_exacta() -> None:
    nominatim = NominatimSimulado([COORDENADA_CHALCO])
    adaptador = AdaptadorGeocodificacion(_configuracion(), httpx.MockTransport(nominatim))

    coordenada = adaptador.geocodificar_direccion(DIRECCION_PRIVADA)

    assert coordenada is not None
    assert (coordenada.latitud, coordenada.longitud) == (19.2655, -98.8960)
    assert coordenada.fuente == FuenteGeocodificacion.NOMINATIM
    assert not coordenada.es_aproximada
    solicitud = nominatim.solicitudes[0]
    assert solicitud.headers["User-Agent"] == USER_AGENT_PRUEBAS
    assert solicitud.url.params["countrycodes"] == "mx"
    assert solicitud.url.path == "/search"


def test_ag03_sin_red_usa_respaldo_por_colonia_mencionada() -> None:
    adaptador = AdaptadorGeocodificacion(_configuracion(), _transporte_sin_red())

    coordenada = adaptador.geocodificar_direccion(DIRECCION_PRIVADA)

    assert coordenada is not None
    assert coordenada.fuente == FuenteGeocodificacion.CATALOGO_COLONIAS
    assert coordenada.es_aproximada


@pytest.mark.parametrize(
    "transporte",
    [
        _transporte_sin_red(),
        _transporte_con_respuesta([]),
        httpx.MockTransport(lambda _solicitud: httpx.Response(200, text="no es json")),
        httpx.MockTransport(lambda _solicitud: httpx.Response(503)),
    ],
)
def test_ag03_sin_resultado_ni_colonia_devuelve_none(transporte: httpx.BaseTransport) -> None:
    adaptador = AdaptadorGeocodificacion(_configuracion(), transporte)

    assert adaptador.geocodificar_direccion(DIRECCION_SIN_COLONIA) is None


def test_ag03_puerto_muerto_cae_al_respaldo_como_osrm() -> None:
    adaptador = AdaptadorGeocodificacion(_configuracion("http://127.0.0.1:9"))

    coordenada = adaptador.geocodificar_direccion(DIRECCION_PRIVADA)

    assert coordenada is not None
    assert coordenada.fuente == FuenteGeocodificacion.CATALOGO_COLONIAS


def test_ag03_configuracion_rechaza_protocolos_no_permitidos() -> None:
    with pytest.raises(ValidationError):
        _configuracion("javascript:alert(1)")


def test_ag03_usar_colonia_incorpora_pasajero_con_riesgo(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    entorno = _construir_entorno(cliente_api, tmp_path, _transporte_sin_red())

    resultado = entorno.servicio.usar_colonia(entorno.escenario(), 51, USUARIO_PLANEADOR)

    assert resultado.resuelto
    assert resultado.bandera_riesgo is not None
    assert resultado.bandera_riesgo.tipo == TipoRiesgo.UBICACION_APROXIMADA
    assert len(entorno.repositorio.obtener_pasajeros_escenario(entorno.escenario_id)) == 50
    assert entorno.escenario().total_pasajeros == 50
    assert _filas_pendientes(entorno) == [52, 53]


def test_ag03_usar_colonia_sin_colonia_de_referencia_se_rechaza(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    entorno = _construir_entorno(cliente_api, tmp_path, _transporte_sin_red())

    with pytest.raises(ErrorValidacionEntrada):
        entorno.servicio.usar_colonia(entorno.escenario(), 52, USUARIO_PLANEADOR)
    assert _filas_pendientes(entorno) == [51, 52, 53]


def test_ag03_excluir_deja_el_registro_para_el_coordinador(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    entorno = _construir_entorno(cliente_api, tmp_path, _transporte_sin_red())

    resultado = entorno.servicio.excluir(entorno.escenario(), 53, USUARIO_PLANEADOR)

    assert resultado.resuelto
    assert _filas_pendientes(entorno) == [51, 52]
    excluidos = entorno.servicio.listar_excluidos(entorno.escenario())
    assert [registro.numero_fila for registro in excluidos] == [53]
    assert len(entorno.repositorio.obtener_errores_demanda(entorno.escenario_id)) == 3
    assert len(entorno.repositorio.obtener_pasajeros_escenario(entorno.escenario_id)) == 49


def test_ag03_dar_direccion_guarda_solo_coordenadas(
    cliente_api: TestClient, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    entorno = _construir_entorno(
        cliente_api, tmp_path, _transporte_con_respuesta([COORDENADA_CHALCO])
    )
    caplog.set_level(logging.DEBUG)

    resultado = entorno.servicio.dar_direccion(
        entorno.escenario(), 52, DIRECCION_PRIVADA, USUARIO_PLANEADOR
    )

    assert resultado.resuelto
    assert resultado.bandera_riesgo is None
    assert _filas_pendientes(entorno) == [51, 53]
    pasajeros = entorno.repositorio.obtener_pasajeros_escenario(entorno.escenario_id)
    auditoria = entorno.repositorio.listar_registros_auditoria(entorno.escenario_id)
    rastro = repr(pasajeros) + repr(auditoria) + repr(resultado) + caplog.text
    assert "Hidalgo" not in rastro
    assert any(r.detalles.get("origen") == "AGENTE_COPILOTO" for r in auditoria)


def test_ag03_dar_direccion_sin_red_ni_colonia_no_modifica_demanda(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    entorno = _construir_entorno(cliente_api, tmp_path, _transporte_sin_red())

    resultado = entorno.servicio.dar_direccion(
        entorno.escenario(), 52, DIRECCION_SIN_COLONIA, USUARIO_PLANEADOR
    )

    assert not resultado.resuelto
    assert _filas_pendientes(entorno) == [51, 52, 53]
    assert len(entorno.repositorio.obtener_pasajeros_escenario(entorno.escenario_id)) == 49


def test_ag03_dar_direccion_fuera_del_poligono_se_rechaza(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    entorno = _construir_entorno(
        cliente_api, tmp_path, _transporte_con_respuesta([COORDENADA_MONTERREY])
    )

    resultado = entorno.servicio.dar_direccion(
        entorno.escenario(), 52, DIRECCION_SIN_COLONIA, USUARIO_PLANEADOR
    )

    assert not resultado.resuelto
    assert "120 km" in resultado.mensaje
    assert _filas_pendientes(entorno) == [51, 52, 53]


def test_ag03_fila_no_pendiente_se_rechaza(cliente_api: TestClient, tmp_path: Path) -> None:
    entorno = _construir_entorno(cliente_api, tmp_path, _transporte_sin_red())
    entorno.servicio.usar_colonia(entorno.escenario(), 51, USUARIO_PLANEADOR)

    with pytest.raises(ErrorNoEncontrado):
        entorno.servicio.usar_colonia(entorno.escenario(), 51, USUARIO_PLANEADOR)
    with pytest.raises(ErrorNoEncontrado):
        entorno.servicio.excluir(entorno.escenario(), 7, USUARIO_PLANEADOR)


def test_ag03_tres_opciones_dejan_el_padron_sin_pendientes(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    entorno = _construir_entorno(
        cliente_api, tmp_path, _transporte_con_respuesta([COORDENADA_CHALCO])
    )

    entorno.servicio.usar_colonia(entorno.escenario(), 51, USUARIO_PLANEADOR)
    entorno.servicio.dar_direccion(entorno.escenario(), 52, DIRECCION_PRIVADA, USUARIO_PLANEADOR)
    entorno.servicio.excluir(entorno.escenario(), 53, USUARIO_PLANEADOR)

    assert _filas_pendientes(entorno) == []
    assert entorno.escenario().total_pasajeros == 51
