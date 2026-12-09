from dataclasses import dataclass

from fastapi import Request

from aplicacion.adaptadores.cartografia import AdaptadorCartografia
from aplicacion.adaptadores.copiloto_llm import AdaptadorCopilotoLlm
from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.repositorios.repositorio_postgis import RepositorioPostgis
from aplicacion.seguridad.autenticacion import GestorJwt
from aplicacion.seguridad.privacidad import DetectorPrivacidadArco
from aplicacion.servicios.servicio_auditoria_as_is import ServicioAuditoriaAsIs
from aplicacion.servicios.servicio_decisiones import ServicioDecisionesRutas
from aplicacion.servicios.servicio_gobernanza import ServicioGobernanza
from aplicacion.servicios.servicio_impacto_exportacion import ServicioImpactoExportacion
from aplicacion.servicios.servicio_optimizacion import ServicioOptimizacionRutas
from aplicacion.servicios.servicio_plantillas import ServicioPlantillas
from aplicacion.servicios.servicio_privacidad_demanda import ServicioEscenariosDemanda
from aplicacion.servicios.servicio_reglas_ia import ServicioReglasIa
from aplicacion.servicios.validador_nom087 import ValidadorNom087Lft


@dataclass(frozen=True)
class ContenedorServicios:
    configuracion: ConfiguracionAplicacion
    repositorio: RepositorioTraxCopilot
    gestor_jwt: GestorJwt
    adaptador_cartografia: AdaptadorCartografia
    adaptador_llm: AdaptadorCopilotoLlm
    servicio_gobernanza: ServicioGobernanza
    servicio_escenarios: ServicioEscenariosDemanda
    servicio_plantillas: ServicioPlantillas
    servicio_auditoria: ServicioAuditoriaAsIs
    servicio_reglas_ia: ServicioReglasIa
    servicio_optimizacion: ServicioOptimizacionRutas
    servicio_decisiones: ServicioDecisionesRutas
    servicio_impacto_exportacion: ServicioImpactoExportacion


def construir_contenedor(
    configuracion: ConfiguracionAplicacion,
    repositorio_inyectado: RepositorioTraxCopilot | None = None,
) -> ContenedorServicios:
    repositorio = repositorio_inyectado or RepositorioPostgis(configuracion.url_base_datos)
    detector_privacidad = DetectorPrivacidadArco()
    gestor_jwt = GestorJwt(configuracion)
    adaptador_cartografia = AdaptadorCartografia(configuracion)
    adaptador_llm = AdaptadorCopilotoLlm(configuracion)
    validador_nom087 = ValidadorNom087Lft()
    servicio_gobernanza = ServicioGobernanza(repositorio, detector_privacidad)
    servicio_escenarios = ServicioEscenariosDemanda(
        repositorio,
        detector_privacidad,
        servicio_gobernanza,
    )
    servicio_plantillas = ServicioPlantillas(repositorio, servicio_gobernanza)
    servicio_auditoria = ServicioAuditoriaAsIs(
        repositorio,
        servicio_plantillas,
        adaptador_cartografia,
        configuracion,
    )
    servicio_reglas_ia = ServicioReglasIa(
        repositorio,
        adaptador_llm,
        detector_privacidad,
        servicio_gobernanza,
    )
    servicio_optimizacion = ServicioOptimizacionRutas(
        repositorio,
        servicio_plantillas,
        adaptador_cartografia,
        validador_nom087,
        servicio_gobernanza,
        configuracion,
    )
    servicio_decisiones = ServicioDecisionesRutas(
        repositorio,
        servicio_plantillas,
        adaptador_cartografia,
        adaptador_llm,
        validador_nom087,
        servicio_gobernanza,
        configuracion,
    )
    servicio_impacto_exportacion = ServicioImpactoExportacion(
        repositorio,
        servicio_plantillas,
        servicio_gobernanza,
        configuracion,
    )
    return ContenedorServicios(
        configuracion=configuracion,
        repositorio=repositorio,
        gestor_jwt=gestor_jwt,
        adaptador_cartografia=adaptador_cartografia,
        adaptador_llm=adaptador_llm,
        servicio_gobernanza=servicio_gobernanza,
        servicio_escenarios=servicio_escenarios,
        servicio_plantillas=servicio_plantillas,
        servicio_auditoria=servicio_auditoria,
        servicio_reglas_ia=servicio_reglas_ia,
        servicio_optimizacion=servicio_optimizacion,
        servicio_decisiones=servicio_decisiones,
        servicio_impacto_exportacion=servicio_impacto_exportacion,
    )


def obtener_contenedor(solicitud: Request) -> ContenedorServicios:
    return solicitud.app.state.contenedor
