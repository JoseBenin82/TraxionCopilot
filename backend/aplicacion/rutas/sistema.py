from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import EstadoComponente, EstadoSalud
from aplicacion.esquemas.sistema import ComponentesSalud, RespuestaSalud

enrutador_sistema = APIRouter(tags=["Sistema"])


@enrutador_sistema.get(
    "/health",
    response_model=RespuestaSalud,
    response_model_by_alias=True,
    summary="Verificar salud del servicio y dependencias",
)
def verificar_salud(
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaSalud:
    bd_activa = contenedor.repositorio.verificar_salud_bd()
    estado_bd = EstadoComponente.ACTIVO if bd_activa else EstadoComponente.CAIDO
    estado_cartografia = contenedor.adaptador_cartografia.verificar_disponibilidad()
    estado_llm = contenedor.adaptador_llm.verificar_disponibilidad()
    estado_general = EstadoSalud.SALUDABLE if bd_activa else EstadoSalud.DEGRADADO
    return RespuestaSalud(
        estado=estado_general,
        version=contenedor.configuracion.version_aplicacion,
        marca_tiempo=datetime.now(UTC),
        componentes=ComponentesSalud(
            base_datos_postgis=estado_bd,
            motor_cartografia=estado_cartografia,
            solver_ortools=EstadoComponente.ACTIVO,
            copiloto_llm_cero_retencion=estado_llm,
        ),
    )
