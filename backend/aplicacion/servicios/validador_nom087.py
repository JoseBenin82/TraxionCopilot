from dataclasses import dataclass

from aplicacion.dominio.zonas_restringidas import buscar_zona_restringida_en_punto
from aplicacion.esquemas.optimizacion import PlanRuta, ValidacionNom087
from aplicacion.esquemas.plantillas import ReglasDuras

MINUTOS_JORNADA_LFT_DIARIA = 480


@dataclass(frozen=True)
class ResultadoValidacionDura:
    es_valido: bool
    motivo_bloqueo: str | None
    requiere_relevo: bool
    descanso_programado: bool


class ValidadorNom087Lft:
    def validar_ruta_individual(
        self,
        duracion_conduccion_minutos: int,
        pasajeros_asignados: int,
        capacidad_vehiculo: int,
        reglas_duras: ReglasDuras,
        coordenadas_paradas: list[tuple[float, float]],
        turno_id: str,
    ) -> ResultadoValidacionDura:
        if pasajeros_asignados > capacidad_vehiculo:
            return ResultadoValidacionDura(
                es_valido=False,
                motivo_bloqueo=(
                    f"Sobrecupo detectado ({pasajeros_asignados} pasajeros en unidad de "
                    f"{capacidad_vehiculo} plazas)."
                ),
                requiere_relevo=False,
                descanso_programado=False,
            )
        for latitud, longitud in coordenadas_paradas:
            zona = buscar_zona_restringida_en_punto(
                latitud,
                longitud,
                reglas_duras.zonas_restringidas_ids,
                turno_id=turno_id,
            )
            if zona is not None:
                return ResultadoValidacionDura(
                    es_valido=False,
                    motivo_bloqueo=(
                        f"Parada dentro de poligono restringido ISO 39001: {zona.nombre} "
                        f"({zona.zona_id})."
                    ),
                    requiere_relevo=False,
                    descanso_programado=False,
                )
        limite_continuo = reglas_duras.minutos_maximos_conduccion_continua
        if duracion_conduccion_minutos > limite_continuo:
            return ResultadoValidacionDura(
                es_valido=False,
                motivo_bloqueo=(
                    f"Infraccion NOM-087-SCT-2-2017: conduccion continua de "
                    f"{duracion_conduccion_minutos} min excede el limite de {limite_continuo} min."
                ),
                requiere_relevo=True,
                descanso_programado=False,
            )
        descanso_programado = duracion_conduccion_minutos >= int(limite_continuo * 0.75)
        return ResultadoValidacionDura(
            es_valido=True,
            motivo_bloqueo=None,
            requiere_relevo=False,
            descanso_programado=descanso_programado,
        )

    def construir_validacion_nom087(
        self,
        duracion_conduccion_minutos: int,
        reglas_duras: ReglasDuras,
    ) -> ValidacionNom087:
        limite_continuo = reglas_duras.minutos_maximos_conduccion_continua
        cumple = duracion_conduccion_minutos <= limite_continuo
        return ValidacionNom087(
            cumple=cumple,
            minutos_conduccion_continua=duracion_conduccion_minutos,
            descanso_requerido_programado=True,
            requiere_relevo_operador=not cumple,
        )

    def validar_encadenamiento_turnos(
        self,
        rutas: list[PlanRuta],
        reglas_duras: ReglasDuras,
    ) -> list[PlanRuta]:
        acumulado_por_patio: dict[str, int] = {}
        actualizadas: list[PlanRuta] = []
        for ruta in rutas:
            clave = f"{ruta.patio_id}:{ruta.tipo_vehiculo.value}"
            previo = acumulado_por_patio.get(clave, 0)
            nuevo_total = previo + ruta.duracion_estimada_minutos
            requiere_relevo = nuevo_total > MINUTOS_JORNADA_LFT_DIARIA
            if requiere_relevo:
                acumulado_por_patio[clave] = ruta.duracion_estimada_minutos
            else:
                acumulado_por_patio[clave] = nuevo_total
            validacion = ValidacionNom087(
                cumple=ruta.duracion_estimada_minutos
                <= reglas_duras.minutos_maximos_conduccion_continua,
                minutos_conduccion_continua=ruta.duracion_estimada_minutos,
                descanso_requerido_programado=True,
                requiere_relevo_operador=requiere_relevo,
            )
            actualizadas.append(ruta.model_copy(update={"validacion_nom087": validacion}))
        return actualizadas
