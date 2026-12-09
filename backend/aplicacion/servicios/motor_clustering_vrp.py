from dataclasses import dataclass

import numpy as np
from ortools.constraint_solver import pywrapcp, routing_enums_pb2
from sklearn.cluster import AgglomerativeClustering

from aplicacion.dominio.enumeraciones import ModoObjetivo, TipoVehiculo
from aplicacion.dominio.geometria import (
    calcular_distancia_haversine_metros,
    proyectar_a_nodo_vial,
)
from aplicacion.dominio.zonas_restringidas import (
    buscar_zona_restringida_en_punto,
    desplazar_fuera_de_zona,
)
from aplicacion.repositorios.interfaz import PasajeroAnonimizado


@dataclass(frozen=True)
class ParadaAgrupada:
    parada_id: str
    nombre: str
    latitud: float
    longitud: float
    tokens_pasajeros: tuple[str, ...]
    caminata_maxima_m: float
    caminata_promedio_m: float


@dataclass(frozen=True)
class VehiculoCandidato:
    patio_id: str
    latitud_patio: float
    longitud_patio: float
    tipo_vehiculo: TipoVehiculo
    capacidad: int
    es_electrico: bool


@dataclass(frozen=True)
class RutaResueltaSolver:
    indice_vehiculo: int
    indices_paradas: tuple[int, ...]


class ContextoMatrizSolver:
    def __init__(
        self,
        gestor: pywrapcp.RoutingIndexManager,
        matriz_distancias_m: list[list[int]],
        matriz_duraciones_min: list[list[int]],
        demandas_nodos: list[int],
    ) -> None:
        self._gestor = gestor
        self._distancias = matriz_distancias_m
        self._duraciones = matriz_duraciones_min
        self._demandas = demandas_nodos

    def callback_distancia(self, desde_indice: int, hacia_indice: int) -> int:
        nodo_origen = self._gestor.IndexToNode(desde_indice)
        nodo_destino = self._gestor.IndexToNode(hacia_indice)
        return self._distancias[nodo_origen][nodo_destino]

    def callback_tiempo(self, desde_indice: int, hacia_indice: int) -> int:
        nodo_origen = self._gestor.IndexToNode(desde_indice)
        nodo_destino = self._gestor.IndexToNode(hacia_indice)
        return self._duraciones[nodo_origen][nodo_destino]

    def callback_demanda(self, desde_indice: int) -> int:
        nodo = self._gestor.IndexToNode(desde_indice)
        return self._demandas[nodo]


class AgrupadorParadasGeoespacial:
    def agrupar_pasajeros_turno(
        self,
        turno_id: str,
        pasajeros: list[PasajeroAnonimizado],
        radio_maximo_m: int,
        zonas_restringidas_ids: list[str],
        capacidad_maxima_parada: int,
    ) -> list[ParadaAgrupada]:
        if not pasajeros:
            return []
        grupos_indices = self._obtener_clusters_indices(pasajeros, radio_maximo_m)
        paradas: list[ParadaAgrupada] = []
        contador = 1
        for indices in grupos_indices:
            miembros = [pasajeros[i] for i in indices]
            for subgrupo in self._dividir_por_capacidad(miembros, capacidad_maxima_parada):
                paradas.append(
                    self._construir_parada(
                        turno_id=turno_id,
                        numero=contador,
                        miembros=subgrupo,
                        zonas_restringidas_ids=zonas_restringidas_ids,
                    ),
                )
                contador += 1
        return paradas

    def _obtener_clusters_indices(
        self,
        pasajeros: list[PasajeroAnonimizado],
        radio_maximo_m: int,
    ) -> list[list[int]]:
        total = len(pasajeros)
        if total == 1:
            return [[0]]
        matriz = np.zeros((total, total), dtype=float)
        for indice_i in range(total):
            for indice_j in range(indice_i + 1, total):
                dist = calcular_distancia_haversine_metros(
                    pasajeros[indice_i].latitud_nodo,
                    pasajeros[indice_i].longitud_nodo,
                    pasajeros[indice_j].latitud_nodo,
                    pasajeros[indice_j].longitud_nodo,
                )
                matriz[indice_i, indice_j] = dist
                matriz[indice_j, indice_i] = dist
        umbral_diametro = max(180.0, float(radio_maximo_m) * 1.75)
        agrupador = AgglomerativeClustering(
            n_clusters=None,
            metric="precomputed",
            linkage="complete",
            distance_threshold=umbral_diametro,
        )
        etiquetas = agrupador.fit_predict(matriz)
        grupos: dict[int, list[int]] = {}
        for indice, etiqueta in enumerate(etiquetas):
            grupos.setdefault(int(etiqueta), []).append(indice)
        return list(grupos.values())

    def _dividir_por_capacidad(
        self,
        miembros: list[PasajeroAnonimizado],
        capacidad_maxima: int,
    ) -> list[list[PasajeroAnonimizado]]:
        if len(miembros) <= capacidad_maxima:
            return [miembros]
        resultado: list[list[PasajeroAnonimizado]] = []
        for inicio in range(0, len(miembros), capacidad_maxima):
            resultado.append(miembros[inicio : inicio + capacidad_maxima])
        return resultado

    def _construir_parada(
        self,
        turno_id: str,
        numero: int,
        miembros: list[PasajeroAnonimizado],
        zonas_restringidas_ids: list[str],
    ) -> ParadaAgrupada:
        lat_centro = sum(item.latitud_nodo for item in miembros) / len(miembros)
        lon_centro = sum(item.longitud_nodo for item in miembros) / len(miembros)
        lat_segura, lon_segura = proyectar_a_nodo_vial(lat_centro, lon_centro)
        zona = buscar_zona_restringida_en_punto(
            lat_segura,
            lon_segura,
            zonas_restringidas_ids,
            turno_id=turno_id,
        )
        if zona is not None:
            lat_segura, lon_segura = desplazar_fuera_de_zona(lat_segura, lon_segura, zona)
        caminatas = [
            calcular_distancia_haversine_metros(
                item.latitud_nodo,
                item.longitud_nodo,
                lat_segura,
                lon_segura,
            )
            for item in miembros
        ]
        return ParadaAgrupada(
            parada_id=f"PAR-{turno_id}-{numero:02d}",
            nombre=f"Parada Estandar {numero:02d} ({turno_id})",
            latitud=lat_segura,
            longitud=lon_segura,
            tokens_pasajeros=tuple(item.token_pasajero for item in miembros),
            caminata_maxima_m=round(max(caminatas), 1),
            caminata_promedio_m=round(sum(caminatas) / len(caminatas), 1),
        )


class ResolvedorCvrptwOrTools:
    def __init__(self, tiempo_limite_segundos: int) -> None:
        self._tiempo_limite_segundos = tiempo_limite_segundos

    def resolver_turno(
        self,
        vehiculos: list[VehiculoCandidato],
        paradas: list[ParadaAgrupada],
        matriz_distancias_m: list[list[int]],
        matriz_duraciones_min: list[list[int]],
        indices_inicio: list[int],
        indice_destino: int,
        modo_objetivo: ModoObjetivo,
        limite_conduccion_min: int,
        maximo_km_por_unidad: float | None = None,
    ) -> list[RutaResueltaSolver]:
        total_nodos = len(matriz_distancias_m)
        num_vehiculos = len(vehiculos)
        indices_fin = [indice_destino] * num_vehiculos
        gestor = pywrapcp.RoutingIndexManager(
            total_nodos, num_vehiculos, indices_inicio, indices_fin
        )
        enrutador = pywrapcp.RoutingModel(gestor)
        demandas = self._construir_demandas_nodos(total_nodos, len(indices_inicio), paradas)
        contexto = ContextoMatrizSolver(
            gestor=gestor,
            matriz_distancias_m=matriz_distancias_m,
            matriz_duraciones_min=matriz_duraciones_min,
            demandas_nodos=demandas,
        )
        self._configurar_dimensiones(
            enrutador=enrutador,
            gestor=gestor,
            contexto=contexto,
            vehiculos=vehiculos,
            demandas=demandas,
            inicio_paradas=len(indices_inicio),
            cantidad_paradas=len(paradas),
            modo_objetivo=modo_objetivo,
            limite_conduccion_min=limite_conduccion_min,
            maximo_km_por_unidad=maximo_km_por_unidad,
        )
        parametros = pywrapcp.DefaultRoutingSearchParameters()
        parametros.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        parametros.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )
        milisegundos_turno = max(300, min(self._tiempo_limite_segundos * 250, 1200))
        parametros.time_limit.FromMilliseconds(milisegundos_turno)
        parametros.solution_limit = 40
        solucion = enrutador.SolveWithParameters(parametros)
        if solucion is None:
            return []
        return self._extraer_rutas(
            gestor=gestor,
            enrutador=enrutador,
            solucion=solucion,
            num_vehiculos=num_vehiculos,
            inicio_paradas=len(indices_inicio),
            cantidad_paradas=len(paradas),
        )

    def _construir_demandas_nodos(
        self,
        total_nodos: int,
        inicio_paradas: int,
        paradas: list[ParadaAgrupada],
    ) -> list[int]:
        demandas = [0] * total_nodos
        for offset, parada in enumerate(paradas):
            demandas[inicio_paradas + offset] = len(parada.tokens_pasajeros)
        return demandas

    def _configurar_dimensiones(
        self,
        enrutador: pywrapcp.RoutingModel,
        gestor: pywrapcp.RoutingIndexManager,
        contexto: ContextoMatrizSolver,
        vehiculos: list[VehiculoCandidato],
        demandas: list[int],
        inicio_paradas: int,
        cantidad_paradas: int,
        modo_objetivo: ModoObjetivo,
        limite_conduccion_min: int,
        maximo_km_por_unidad: float | None,
    ) -> None:
        id_dist = enrutador.RegisterTransitCallback(contexto.callback_distancia)
        enrutador.SetArcCostEvaluatorOfAllVehicles(id_dist)
        id_demanda = enrutador.RegisterUnaryTransitCallback(contexto.callback_demanda)
        capacidades = [vehiculo.capacidad for vehiculo in vehiculos]
        enrutador.AddDimensionWithVehicleCapacity(id_demanda, 0, capacidades, True, "Capacidad")
        id_tiempo = enrutador.RegisterTransitCallback(contexto.callback_tiempo)
        enrutador.AddDimension(id_tiempo, 15, limite_conduccion_min, True, "Tiempo")
        tope_metros = int((maximo_km_por_unidad or 250.0) * 1000.0)
        enrutador.AddDimension(id_dist, 0, tope_metros, True, "Distancia")
        for indice_vehiculo in range(len(vehiculos)):
            enrutador.SetFixedCostOfVehicle(15000, indice_vehiculo)
        if modo_objetivo == ModoObjetivo.MAXIMIZAR_BENEFICIARIOS:
            for offset in range(cantidad_paradas):
                nodo = inicio_paradas + offset
                penalizacion = max(1, demandas[nodo]) * 250000
                enrutador.AddDisjunction([gestor.NodeToIndex(nodo)], penalizacion)

    def _extraer_rutas(
        self,
        gestor: pywrapcp.RoutingIndexManager,
        enrutador: pywrapcp.RoutingModel,
        solucion: pywrapcp.Assignment,
        num_vehiculos: int,
        inicio_paradas: int,
        cantidad_paradas: int,
    ) -> list[RutaResueltaSolver]:
        fin_paradas = inicio_paradas + cantidad_paradas
        rutas: list[RutaResueltaSolver] = []
        for idx_veh in range(num_vehiculos):
            indice = enrutador.Start(idx_veh)
            paradas_ruta: list[int] = []
            while not enrutador.IsEnd(indice):
                nodo = gestor.IndexToNode(indice)
                if inicio_paradas <= nodo < fin_paradas:
                    paradas_ruta.append(nodo - inicio_paradas)
                indice = solucion.Value(enrutador.NextVar(indice))
            if paradas_ruta:
                rutas.append(
                    RutaResueltaSolver(
                        indice_vehiculo=idx_veh,
                        indices_paradas=tuple(paradas_ruta),
                    ),
                )
        return rutas
