from aplicacion.errores import ErrorInfactibilidad
from aplicacion.esquemas.agente_copiloto import AlertaRegla
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.esquemas.optimizacion import PlanRuta, SolicitudOptimizarRutas
from aplicacion.esquemas.plantillas import ReglasBlandas
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.servicios.agente_copiloto.estado_agente import (
    ResultadoAgente,
    evaluar_resultado_optimizacion,
)
from aplicacion.servicios.agente_copiloto.evaluacion_reglas import (
    alerta_por_infactibilidad,
    evaluar_cumplimiento_rutas,
)
from aplicacion.servicios.agente_copiloto.sesion_agente import AlmacenSesionesAgente
from aplicacion.servicios.servicio_optimizacion import ServicioOptimizacionRutas
from aplicacion.servicios.servicio_plantillas import ServicioPlantillas


class ServicioRevisionOptimizacion:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        servicio_plantillas: ServicioPlantillas,
        servicio_optimizacion: ServicioOptimizacionRutas,
        almacen_sesiones: AlmacenSesionesAgente,
    ) -> None:
        self._repositorio = repositorio
        self._servicio_plantillas = servicio_plantillas
        self._servicio_optimizacion = servicio_optimizacion
        self._almacen_sesiones = almacen_sesiones

    def optimizar(self, escenario: EscenarioRespuesta, usuario: UsuarioAutenticado) -> str:
        sesion = self._almacen_sesiones.obtener_o_crear(escenario.escenario_id)
        try:
            respuesta = self._servicio_optimizacion.optimizar_escenario(
                SolicitudOptimizarRutas(escenario_id=escenario.escenario_id),
                usuario,
            )
        except ErrorInfactibilidad as error:
            sesion.alerta_infactibilidad = alerta_por_infactibilidad(error)
            return "El motor de optimización no pudo cumplir las reglas duras de la plantilla."
        sesion.alerta_infactibilidad = None
        return f"El motor de optimización generó {len(respuesta.rutas)} ruta(s)."

    def listar_rutas(self, escenario: EscenarioRespuesta) -> list[PlanRuta]:
        return self._repositorio.listar_rutas_escenario(escenario.escenario_id)

    def rutas_vigentes(self, escenario: EscenarioRespuesta) -> list[PlanRuta]:
        rutas = self.listar_rutas(escenario)
        asignados = sum(ruta.pasajeros_asignados for ruta in rutas)
        return rutas if rutas and asignados == escenario.total_pasajeros else []

    def hay_rutas_desactualizadas(self, escenario: EscenarioRespuesta) -> bool:
        return bool(self.listar_rutas(escenario)) and not self.rutas_vigentes(escenario)

    def reglas_efectivas(self, escenario: EscenarioRespuesta) -> ReglasBlandas:
        _plantilla, reglas = self._servicio_plantillas.obtener_plantilla_y_reglas_efectivas(
            escenario.escenario_id,
        )
        return reglas

    def alerta_infactibilidad(self, escenario: EscenarioRespuesta) -> AlertaRegla | None:
        return self._almacen_sesiones.obtener_o_crear(escenario.escenario_id).alerta_infactibilidad

    def evaluar_alertas(
        self,
        escenario: EscenarioRespuesta,
        rutas: list[PlanRuta],
    ) -> list[AlertaRegla]:
        return evaluar_cumplimiento_rutas(rutas, self.reglas_efectivas(escenario))

    def evaluar(self, escenario: EscenarioRespuesta) -> ResultadoAgente | None:
        alerta_infactible = self.alerta_infactibilidad(escenario)
        if alerta_infactible is not None:
            return evaluar_resultado_optimizacion([alerta_infactible], 0)
        rutas = self.rutas_vigentes(escenario)
        if not rutas:
            return None
        return evaluar_resultado_optimizacion(self.evaluar_alertas(escenario, rutas), len(rutas))
