from dataclasses import dataclass
from datetime import UTC, datetime

from aplicacion.adaptadores.geocodificacion import AdaptadorGeocodificacion, CoordenadaGeocodificada
from aplicacion.dominio.enumeraciones import EstadoEscenario, TipoEventoAuditoria
from aplicacion.dominio.geometria import calcular_distancia_haversine_metros, proyectar_a_nodo_vial
from aplicacion.errores import ErrorNoEncontrado, ErrorValidacionEntrada
from aplicacion.esquemas.agente_copiloto import (
    BanderaRiesgo,
    RegistroPendiente,
    TipoAccionAgente,
    TipoRiesgo,
)
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.repositorios.interfaz import PasajeroAnonimizado, RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.seguridad.privacidad import DetectorPrivacidadArco
from aplicacion.servicios.agente_copiloto.registros_pendientes import (
    detectar_registros_pendientes,
)
from aplicacion.servicios.agente_copiloto.sesion_agente import AlmacenSesionesAgente
from aplicacion.servicios.servicio_gobernanza import ServicioGobernanza
from aplicacion.servicios.servicio_privacidad_demanda import RADIO_POLIGONO_MAXIMO_METROS

ORIGEN_EVENTO_AGENTE = "AGENTE_COPILOTO"


@dataclass(frozen=True)
class ResultadoResolucion:
    numero_fila: int
    accion: TipoAccionAgente
    resuelto: bool
    mensaje: str
    bandera_riesgo: BanderaRiesgo | None = None


class ServicioResolucionRegistros:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        detector_privacidad: DetectorPrivacidadArco,
        servicio_gobernanza: ServicioGobernanza,
        geocodificador: AdaptadorGeocodificacion,
        almacen_sesiones: AlmacenSesionesAgente,
    ) -> None:
        self._repositorio = repositorio
        self._detector_privacidad = detector_privacidad
        self._servicio_gobernanza = servicio_gobernanza
        self._geocodificador = geocodificador
        self._almacen_sesiones = almacen_sesiones

    def listar_pendientes(self, escenario: EscenarioRespuesta) -> list[RegistroPendiente]:
        errores = self._repositorio.obtener_errores_demanda(escenario.escenario_id)
        turnos = [turno.turno_id for turno in escenario.turnos]
        excluidos = self._almacen_sesiones.obtener_o_crear(escenario.escenario_id)
        return [
            pendiente
            for pendiente in detectar_registros_pendientes(errores, turnos)
            if pendiente.numero_fila not in excluidos.registros_excluidos
        ]

    def listar_excluidos(self, escenario: EscenarioRespuesta) -> list[RegistroPendiente]:
        sesion = self._almacen_sesiones.obtener_o_crear(escenario.escenario_id)
        return [sesion.registros_excluidos[fila] for fila in sorted(sesion.registros_excluidos)]

    def usar_colonia(
        self,
        escenario: EscenarioRespuesta,
        numero_fila: int,
        usuario: UsuarioAutenticado,
    ) -> ResultadoResolucion:
        pendiente = self._buscar_pendiente(escenario, numero_fila)
        coordenada = self._geocodificador.ubicar_colonia(pendiente.colonia_referencia or "")
        if coordenada is None:
            raise ErrorValidacionEntrada(
                f"La fila {numero_fila} no trae una colonia de referencia reconocida. "
                "Escribe la dirección o exclúyela.",
            )
        return self._incorporar_pasajero(
            escenario, pendiente, coordenada, TipoAccionAgente.USAR_COLONIA, usuario
        )

    def dar_direccion(
        self,
        escenario: EscenarioRespuesta,
        numero_fila: int,
        direccion: str,
        usuario: UsuarioAutenticado,
    ) -> ResultadoResolucion:
        pendiente = self._buscar_pendiente(escenario, numero_fila)
        if not direccion.strip():
            raise ErrorValidacionEntrada("Escribe la dirección para poder ubicar el registro.")
        coordenada = self._geocodificador.geocodificar_direccion(direccion)
        if coordenada is None:
            return ResultadoResolucion(
                numero_fila=numero_fila,
                accion=TipoAccionAgente.DAR_DIRECCION,
                resuelto=False,
                mensaje=(
                    f"No pude ubicar la dirección de la fila {numero_fila}. Revísala, usa la "
                    "colonia de referencia o excluye el registro."
                ),
            )
        return self._incorporar_pasajero(
            escenario, pendiente, coordenada, TipoAccionAgente.DAR_DIRECCION, usuario
        )

    def excluir(
        self,
        escenario: EscenarioRespuesta,
        numero_fila: int,
        usuario: UsuarioAutenticado,
    ) -> ResultadoResolucion:
        pendiente = self._buscar_pendiente(escenario, numero_fila)
        sesion = self._almacen_sesiones.obtener_o_crear(escenario.escenario_id)
        sesion.registros_excluidos[numero_fila] = pendiente
        self._registrar_auditoria(escenario, usuario, TipoAccionAgente.EXCLUIR, numero_fila, False)
        return ResultadoResolucion(
            numero_fila=numero_fila,
            accion=TipoAccionAgente.EXCLUIR,
            resuelto=True,
            mensaje=(
                f"La fila {numero_fila} queda excluida de la optimización y en la lista de "
                "pendientes para el coordinador."
            ),
        )

    def _buscar_pendiente(
        self,
        escenario: EscenarioRespuesta,
        numero_fila: int,
    ) -> RegistroPendiente:
        pendiente = next(
            (p for p in self.listar_pendientes(escenario) if p.numero_fila == numero_fila),
            None,
        )
        if pendiente is None:
            raise ErrorNoEncontrado(f"La fila {numero_fila} no está pendiente de ubicación.")
        return pendiente

    def _incorporar_pasajero(
        self,
        escenario: EscenarioRespuesta,
        pendiente: RegistroPendiente,
        coordenada: CoordenadaGeocodificada,
        accion: TipoAccionAgente,
        usuario: UsuarioAutenticado,
    ) -> ResultadoResolucion:
        if not self._esta_dentro_del_poligono(escenario, coordenada):
            return ResultadoResolucion(
                numero_fila=pendiente.numero_fila,
                accion=accion,
                resuelto=False,
                mensaje=(
                    f"La ubicación encontrada para la fila {pendiente.numero_fila} está a más de "
                    "120 km de la planta. Revisa la dirección o elige otra opción."
                ),
            )
        self._guardar_pasajero(escenario, pendiente, coordenada)
        bandera = self._marcar_riesgo(escenario, pendiente.numero_fila, coordenada)
        self._registrar_auditoria(
            escenario, usuario, accion, pendiente.numero_fila, coordenada.es_aproximada
        )
        return ResultadoResolucion(
            numero_fila=pendiente.numero_fila,
            accion=accion,
            resuelto=True,
            mensaje=self._mensaje_incorporado(pendiente.numero_fila, coordenada),
            bandera_riesgo=bandera,
        )

    def _esta_dentro_del_poligono(
        self,
        escenario: EscenarioRespuesta,
        coordenada: CoordenadaGeocodificada,
    ) -> bool:
        distancia = calcular_distancia_haversine_metros(
            coordenada.latitud,
            coordenada.longitud,
            escenario.ubicacion_destino.latitud,
            escenario.ubicacion_destino.longitud,
        )
        return distancia <= RADIO_POLIGONO_MAXIMO_METROS

    def _guardar_pasajero(
        self,
        escenario: EscenarioRespuesta,
        pendiente: RegistroPendiente,
        coordenada: CoordenadaGeocodificada,
    ) -> None:
        escenario_id = escenario.escenario_id
        latitud, longitud = proyectar_a_nodo_vial(coordenada.latitud, coordenada.longitud)
        nuevo = PasajeroAnonimizado(
            token_pasajero=self._detector_privacidad.generar_token_pasajero(
                str(escenario_id),
                f"FILA-{pendiente.numero_fila}:{pendiente.numero_fila}",
            ),
            escenario_id=escenario_id,
            turno_id=pendiente.turno_id or escenario.turnos[0].turno_id,
            latitud_nodo=latitud,
            longitud_nodo=longitud,
        )
        pasajeros = [*self._repositorio.obtener_pasajeros_escenario(escenario_id), nuevo]
        errores = [
            error
            for error in self._repositorio.obtener_errores_demanda(escenario_id)
            if error.numero_fila != pendiente.numero_fila
        ]
        self._repositorio.guardar_demanda_anonimizada(escenario_id, pasajeros, errores)
        self._repositorio.actualizar_escenario(
            escenario.model_copy(
                update={
                    "total_pasajeros": len(pasajeros),
                    "estado": EstadoEscenario.DEMANDA_CARGADA
                    if escenario.estado == EstadoEscenario.BORRADOR
                    else escenario.estado,
                    "actualizado_en": datetime.now(UTC),
                },
            ),
        )

    def _marcar_riesgo(
        self,
        escenario: EscenarioRespuesta,
        numero_fila: int,
        coordenada: CoordenadaGeocodificada,
    ) -> BanderaRiesgo | None:
        if not coordenada.es_aproximada:
            return None
        bandera = BanderaRiesgo(numero_fila=numero_fila, tipo=TipoRiesgo.UBICACION_APROXIMADA)
        sesion = self._almacen_sesiones.obtener_o_crear(escenario.escenario_id)
        sesion.banderas_riesgo[numero_fila] = bandera
        return bandera

    def _mensaje_incorporado(self, numero_fila: int, coordenada: CoordenadaGeocodificada) -> str:
        if coordenada.es_aproximada:
            return (
                f"La fila {numero_fila} se ubicó con las coordenadas aproximadas de su colonia "
                "y queda marcada con riesgo de ubicación aproximada."
            )
        return f"La fila {numero_fila} se ubicó con la dirección y ya forma parte de la demanda."

    def _registrar_auditoria(
        self,
        escenario: EscenarioRespuesta,
        usuario: UsuarioAutenticado,
        accion: TipoAccionAgente,
        numero_fila: int,
        es_aproximada: bool,
    ) -> None:
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.DEMANDA_INGESTADA,
            escenario_id=escenario.escenario_id,
            version_plantilla=escenario.version_plantilla,
            detalles={
                "origen": ORIGEN_EVENTO_AGENTE,
                "accion": accion.value,
                "fila": numero_fila,
                "ubicacion_aproximada": es_aproximada,
            },
            libre_pii_verificado=True,
        )
