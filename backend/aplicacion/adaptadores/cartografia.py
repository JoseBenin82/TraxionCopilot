import time
from dataclasses import dataclass

import httpx

from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.dominio.enumeraciones import EstadoComponente, ProveedorCartografia
from aplicacion.dominio.geometria import (
    calcular_distancia_vial_estimada_metros,
    codificar_polilinea,
)


@dataclass(frozen=True)
class MatrizVial:
    distancias_metros: list[list[float]]
    duraciones_segundos: list[list[float]]
    fuente_real: str


@dataclass(frozen=True)
class ResultadoTrayecto:
    distancia_metros: float
    duracion_segundos: float
    polilinea: str
    fuente_real: str


class AdaptadorCartografia:
    def __init__(self, configuracion: ConfiguracionAplicacion) -> None:
        self._configuracion = configuracion
        self._osrm_pausado_hasta_monotonic = 0.0

    def _puede_consultar_osrm(self) -> bool:
        return time.monotonic() >= self._osrm_pausado_hasta_monotonic

    def _marcar_osrm_no_disponible(self) -> None:
        self._osrm_pausado_hasta_monotonic = time.monotonic() + 30.0

    def verificar_disponibilidad(self) -> EstadoComponente:
        return EstadoComponente.ACTIVO

    def calcular_matriz_distancias_tiempos(
        self,
        puntos: list[tuple[float, float]],
        proveedor: ProveedorCartografia,
        usar_trafico_historico: bool,
    ) -> MatrizVial:
        if (
            len(puntos) <= 45
            and proveedor == ProveedorCartografia.OSRM
            and self._puede_consultar_osrm()
        ):
            matriz_osrm = self._consultar_matriz_osrm(puntos, usar_trafico_historico)
            if matriz_osrm is not None:
                return matriz_osrm
        return self._calcular_matriz_determinista_local(puntos, usar_trafico_historico)

    def calcular_trayecto(
        self,
        puntos: list[tuple[float, float]],
        proveedor: ProveedorCartografia,
        usar_trafico_historico: bool,
    ) -> ResultadoTrayecto:
        if len(puntos) < 2:
            return ResultadoTrayecto(
                distancia_metros=0.0,
                duracion_segundos=0.0,
                polilinea=codificar_polilinea(puntos),
                fuente_real="Determinista local",
            )
        if (
            proveedor == ProveedorCartografia.OSRM
            and len(puntos) <= 30
            and self._puede_consultar_osrm()
        ):
            trayecto_osrm = self._consultar_trayecto_osrm(puntos, usar_trafico_historico)
            if trayecto_osrm is not None:
                return trayecto_osrm
        return self._calcular_trayecto_determinista_local(puntos, usar_trafico_historico)

    def _factor_trafico(self, usar_trafico_historico: bool) -> float:
        return self._configuracion.factor_trafico_hora_pico if usar_trafico_historico else 1.0

    def _consultar_matriz_osrm(
        self,
        puntos: list[tuple[float, float]],
        usar_trafico_historico: bool,
    ) -> MatrizVial | None:
        coordenadas = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in puntos)
        url = (
            f"{self._configuracion.url_motor_osrm}/table/v1/driving/"
            f"{coordenadas}?annotations=distance,duration"
        )
        try:
            with httpx.Client(
                timeout=self._configuracion.tiempo_espera_cartografia_segundos,
            ) as cliente:
                respuesta = cliente.get(url)
            if respuesta.status_code != 200:
                return None
            datos = respuesta.json()
            distancias = datos.get("distances")
            duraciones = datos.get("durations")
            if not distancias or not duraciones:
                return None
            factor = self._factor_trafico(usar_trafico_historico)
            duraciones_ajustadas = [
                [float(valor or 0.0) * factor for valor in fila] for fila in duraciones
            ]
            distancias_limpias = [[float(valor or 0.0) for valor in fila] for fila in distancias]
            return MatrizVial(
                distancias_metros=distancias_limpias,
                duraciones_segundos=duraciones_ajustadas,
                fuente_real="OSRM",
            )
        except (httpx.HTTPError, ValueError, KeyError):
            self._marcar_osrm_no_disponible()
            return None

    def _consultar_trayecto_osrm(
        self,
        puntos: list[tuple[float, float]],
        usar_trafico_historico: bool,
    ) -> ResultadoTrayecto | None:
        coordenadas = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in puntos)
        url = (
            f"{self._configuracion.url_motor_osrm}/route/v1/driving/"
            f"{coordenadas}?overview=full&geometries=polyline"
        )
        try:
            with httpx.Client(
                timeout=self._configuracion.tiempo_espera_cartografia_segundos,
            ) as cliente:
                respuesta = cliente.get(url)
            if respuesta.status_code != 200:
                return None
            datos = respuesta.json()
            rutas = datos.get("routes") or []
            if not rutas:
                return None
            principal = rutas[0]
            factor = self._factor_trafico(usar_trafico_historico)
            return ResultadoTrayecto(
                distancia_metros=float(principal.get("distance", 0.0)),
                duracion_segundos=float(principal.get("duration", 0.0)) * factor,
                polilinea=str(principal.get("geometry", "")),
                fuente_real="OSRM",
            )
        except (httpx.HTTPError, ValueError, KeyError):
            self._marcar_osrm_no_disponible()
            return None

    def _calcular_matriz_determinista_local(
        self,
        puntos: list[tuple[float, float]],
        usar_trafico_historico: bool,
    ) -> MatrizVial:
        velocidad_mps = (self._configuracion.velocidad_urbana_base_kmh * 1000.0) / 3600.0
        factor_trafico = self._factor_trafico(usar_trafico_historico)
        tortuosidad = self._configuracion.factor_tortuosidad_vial
        distancias: list[list[float]] = []
        duraciones: list[list[float]] = []
        for indice_i, (lat_i, lon_i) in enumerate(puntos):
            fila_dist: list[float] = []
            fila_dur: list[float] = []
            for indice_j, (lat_j, lon_j) in enumerate(puntos):
                if indice_i == indice_j:
                    fila_dist.append(0.0)
                    fila_dur.append(0.0)
                    continue
                metros = calcular_distancia_vial_estimada_metros(
                    lat_i,
                    lon_i,
                    lat_j,
                    lon_j,
                    factor_tortuosidad=tortuosidad,
                )
                fila_dist.append(round(metros, 2))
                fila_dur.append(round((metros / velocidad_mps) * factor_trafico, 2))
            distancias.append(fila_dist)
            duraciones.append(fila_dur)
        return MatrizVial(
            distancias_metros=distancias,
            duraciones_segundos=duraciones,
            fuente_real="Motor Vial Determinista Local (respaldo OSRM)",
        )

    def _calcular_trayecto_determinista_local(
        self,
        puntos: list[tuple[float, float]],
        usar_trafico_historico: bool,
    ) -> ResultadoTrayecto:
        velocidad_mps = (self._configuracion.velocidad_urbana_base_kmh * 1000.0) / 3600.0
        factor_trafico = self._factor_trafico(usar_trafico_historico)
        tortuosidad = self._configuracion.factor_tortuosidad_vial
        distancia_total = 0.0
        for indice in range(len(puntos) - 1):
            lat_a, lon_a = puntos[indice]
            lat_b, lon_b = puntos[indice + 1]
            distancia_total += calcular_distancia_vial_estimada_metros(
                lat_a,
                lon_a,
                lat_b,
                lon_b,
                factor_tortuosidad=tortuosidad,
            )
        duracion_total = (distancia_total / velocidad_mps) * factor_trafico
        return ResultadoTrayecto(
            distancia_metros=round(distancia_total, 2),
            duracion_segundos=round(duracion_total, 2),
            polilinea=codificar_polilinea(puntos),
            fuente_real="Motor Vial Determinista Local (respaldo OSRM)",
        )
