from datetime import UTC, datetime

from aplicacion.dominio.enumeraciones import ModoObjetivo, TipoPerfilPlantilla
from aplicacion.esquemas.plantillas import PlantillaEstandar, ReglasBlandas, ReglasDuras

ZONAS_BASE_ISO39001 = [
    "ZONA-ISO39001-PUE-CRUCE-FERREO",
    "ZONA-ISO39001-PUE-TRAMO-NORTE",
]


def construir_plantillas_oficiales() -> list[PlantillaEstandar]:
    marca_tiempo = datetime.now(UTC)
    return [
        PlantillaEstandar(
            plantilla_id="TPL-IND-01",
            nombre="Planta Industrial 3 Turnos — Estandar LIPU",
            tipo_perfil=TipoPerfilPlantilla.PLANTA_INDUSTRIAL,
            modo_objetivo=ModoObjetivo.MINIMIZAR_COSTO_KM,
            version="2026.1",
            activa=True,
            actualizada_en=marca_tiempo,
            reglas_duras=ReglasDuras(
                zonas_restringidas_ids=list(ZONAS_BASE_ISO39001),
            ),
            reglas_blandas=ReglasBlandas(
                radio_maximo_caminata_metros=600,
                tiempo_maximo_a_bordo_minutos=60,
                ocupacion_objetivo_pct=85.0,
                ocupacion_minima_sin_justificacion_pct=65.0,
                holgura_llegada_minutos=15,
                maximo_km_diarios_candidata_ev=120.0,
            ),
        ),
        PlantillaEstandar(
            plantilla_id="TPL-CORP-01",
            nombre="Corporativo Ejecutivo — Estandar LIPU",
            tipo_perfil=TipoPerfilPlantilla.CORPORATIVO,
            modo_objetivo=ModoObjetivo.MINIMIZAR_COSTO_KM,
            version="2026.1",
            activa=True,
            actualizada_en=marca_tiempo,
            reglas_duras=ReglasDuras(
                zonas_restringidas_ids=list(ZONAS_BASE_ISO39001),
            ),
            reglas_blandas=ReglasBlandas(
                radio_maximo_caminata_metros=500,
                tiempo_maximo_a_bordo_minutos=50,
                ocupacion_objetivo_pct=85.0,
                ocupacion_minima_sin_justificacion_pct=70.0,
                holgura_llegada_minutos=15,
                maximo_km_diarios_candidata_ev=120.0,
            ),
        ),
        PlantillaEstandar(
            plantilla_id="TPL-ESC-01",
            nombre="Escolar Seguro — Estandar LIPU Schools",
            tipo_perfil=TipoPerfilPlantilla.ESCOLAR,
            modo_objetivo=ModoObjetivo.MINIMIZAR_COSTO_KM,
            version="2026.1",
            activa=True,
            actualizada_en=marca_tiempo,
            reglas_duras=ReglasDuras(
                zonas_restringidas_ids=list(ZONAS_BASE_ISO39001),
            ),
            reglas_blandas=ReglasBlandas(
                radio_maximo_caminata_metros=400,
                tiempo_maximo_a_bordo_minutos=45,
                ocupacion_objetivo_pct=85.0,
                ocupacion_minima_sin_justificacion_pct=65.0,
                holgura_llegada_minutos=20,
                maximo_km_diarios_candidata_ev=100.0,
            ),
        ),
        PlantillaEstandar(
            plantilla_id="TPL-CAUSA-01",
            nombre="Movilidad con Causa — Fundacion TRAXION",
            tipo_perfil=TipoPerfilPlantilla.MOVILIDAD_CON_CAUSA,
            modo_objetivo=ModoObjetivo.MAXIMIZAR_BENEFICIARIOS,
            version="2026.1",
            activa=True,
            actualizada_en=marca_tiempo,
            reglas_duras=ReglasDuras(
                zonas_restringidas_ids=list(ZONAS_BASE_ISO39001),
            ),
            reglas_blandas=ReglasBlandas(
                radio_maximo_caminata_metros=700,
                tiempo_maximo_a_bordo_minutos=75,
                ocupacion_objetivo_pct=85.0,
                ocupacion_minima_sin_justificacion_pct=60.0,
                holgura_llegada_minutos=15,
                maximo_km_diarios_candidata_ev=120.0,
            ),
        ),
    ]
