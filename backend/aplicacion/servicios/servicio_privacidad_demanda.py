import csv
import io
from collections import Counter
from datetime import UTC, datetime
from uuid import UUID, uuid4

from openpyxl import load_workbook

from aplicacion.dominio.enumeraciones import EstadoEscenario, TipoEventoAuditoria
from aplicacion.dominio.geometria import calcular_distancia_haversine_metros, proyectar_a_nodo_vial
from aplicacion.errores import ErrorNoEncontrado, ErrorValidacionEntrada
from aplicacion.esquemas.escenarios import (
    CumplimientoPrivacidad,
    DemandaPorTurno,
    EscenarioRespuesta,
    ListaEscenariosRespuesta,
    PuntoMapaCalor,
    RespuestaIngestaDemanda,
    SolicitudCrearEscenario,
)
from aplicacion.esquemas.sistema import PuntoGeografico
from aplicacion.repositorios.interfaz import (
    FilaErrorDemanda,
    PasajeroAnonimizado,
    RepositorioTraxCopilot,
)
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.seguridad.privacidad import DetectorPrivacidadArco, normalizar_nombre_columna
from aplicacion.servicios.servicio_gobernanza import ServicioGobernanza

RADIO_POLIGONO_MAXIMO_METROS = 120000.0
COLUMNAS_ID = ("id", "id_empleado", "id_alumno", "id_pasajero", "empleado_id", "codigo")
COLUMNAS_LAT = ("lat", "latitud", "latitude")
COLUMNAS_LON = ("lon", "lng", "longitud", "longitude")
COLUMNAS_TURNO = ("turno", "shift", "shift_id", "turno_id")
COLUMNAS_COLONIA = ("colonia_referencia", "colonia")


def _buscar_valor_fila(fila_norm: dict[str, str], candidatas: tuple[str, ...]) -> str:
    for clave in candidatas:
        valor = fila_norm.get(clave, "").strip()
        if valor:
            return valor
    return ""


def _leer_filas_csv(contenido: bytes) -> tuple[list[str], list[dict[str, str]]]:
    texto = contenido.decode("utf-8-sig", errors="replace")
    lector = csv.DictReader(io.StringIO(texto))
    encabezados = [str(col) for col in (lector.fieldnames or []) if col]
    filas = [
        {str(clave): str(valor or "") for clave, valor in fila.items() if clave} for fila in lector
    ]
    return (encabezados, filas)


def _leer_filas_xlsx(contenido: bytes) -> tuple[list[str], list[dict[str, str]]]:
    libro = load_workbook(filename=io.BytesIO(contenido), read_only=True, data_only=True)
    hoja = libro.active
    if hoja is None:
        return ([], [])
    iterador = hoja.iter_rows(values_only=True)
    primera = next(iterador, None)
    if not primera:
        return ([], [])
    encabezados = [str(celda or "").strip() for celda in primera]
    filas: list[dict[str, str]] = []
    for tupla in iterador:
        if all(valor is None or str(valor).strip() == "" for valor in tupla):
            continue
        fila = {
            encabezados[idx]: "" if idx >= len(tupla) or tupla[idx] is None else str(tupla[idx])
            for idx in range(len(encabezados))
            if encabezados[idx]
        }
        filas.append(fila)
    libro.close()
    return ([col for col in encabezados if col], filas)


class ServicioEscenariosDemanda:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        detector_privacidad: DetectorPrivacidadArco,
        servicio_gobernanza: ServicioGobernanza,
    ) -> None:
        self._repositorio = repositorio
        self._detector_privacidad = detector_privacidad
        self._servicio_gobernanza = servicio_gobernanza

    def crear_escenario(
        self,
        solicitud: SolicitudCrearEscenario,
        usuario: UsuarioAutenticado,
    ) -> EscenarioRespuesta:
        ahora = datetime.now(UTC)
        escenario = EscenarioRespuesta(
            escenario_id=uuid4(),
            nombre=solicitud.nombre,
            nombre_cliente=solicitud.nombre_cliente,
            region=solicitud.region,
            estado=EstadoEscenario.BORRADOR,
            plantilla_id=None,
            version_plantilla=None,
            total_pasajeros=0,
            nombre_destino=solicitud.nombre_destino,
            ubicacion_destino=solicitud.ubicacion_destino,
            turnos=solicitud.turnos,
            patios=solicitud.patios,
            cumple_nom087=True,
            creado_por=usuario.actor_id,
            creado_en=ahora,
            actualizado_en=ahora,
        )
        return self._repositorio.crear_escenario(escenario)

    def listar_escenarios(
        self,
        estado: EstadoEscenario | None,
        region: str | None,
        limite: int,
        desplazamiento: int,
    ) -> ListaEscenariosRespuesta:
        total, elementos = self._repositorio.listar_escenarios(
            estado=estado,
            region=region,
            limite=limite,
            desplazamiento=desplazamiento,
        )
        return ListaEscenariosRespuesta(total=total, elementos=elementos)

    def obtener_escenario(self, escenario_id: UUID) -> EscenarioRespuesta:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        return escenario

    def ingestar_demanda_archivo(
        self,
        escenario_id: UUID,
        nombre_archivo: str,
        contenido: bytes,
        proyectar_nodo_vial: bool,
        usuario: UsuarioAutenticado,
    ) -> RespuestaIngestaDemanda:
        escenario = self.obtener_escenario(escenario_id)
        encabezados, filas = self._leer_archivo_demanda(nombre_archivo, contenido)
        if not filas:
            raise ErrorValidacionEntrada("El archivo de demanda no contiene registros.")
        columnas_pii = self._detector_privacidad.filtrar_columnas_pii(encabezados)
        pasajeros, errores = self._procesar_filas_demanda(
            escenario=escenario,
            filas=filas,
            proyectar_nodo_vial=proyectar_nodo_vial,
        )
        self._repositorio.guardar_demanda_anonimizada(escenario_id, pasajeros, errores)
        escenario_actualizado = escenario.model_copy(
            update={
                "total_pasajeros": len(pasajeros),
                "estado": EstadoEscenario.DEMANDA_CARGADA if pasajeros else escenario.estado,
                "actualizado_en": datetime.now(UTC),
            },
        )
        self._repositorio.actualizar_escenario(escenario_actualizado)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.DEMANDA_INGESTADA,
            escenario_id=escenario_id,
            version_plantilla=escenario.version_plantilla,
            detalles={
                "total_filas": len(filas),
                "pasajeros_validos": len(pasajeros),
                "filas_invalidas": len(errores),
                "columnas_pii_eliminadas": columnas_pii,
            },
            libre_pii_verificado=True,
        )
        return self._construir_respuesta_ingesta(
            escenario_id=escenario_id,
            total_filas=len(filas),
            pasajeros=pasajeros,
            errores=errores,
            columnas_pii=columnas_pii,
            proyectar_nodo_vial=proyectar_nodo_vial,
        )

    def generar_csv_errores_demanda(self, escenario_id: UUID) -> str:
        self.obtener_escenario(escenario_id)
        errores = self._repositorio.obtener_errores_demanda(escenario_id)
        if not errores:
            raise ErrorNoEncontrado(
                "No existen errores de demanda registrados para este escenario."
            )
        salida = io.StringIO()
        escritor = csv.writer(salida)
        escritor.writerow(["fila", "motivo", "detalle_sanitizado_sin_pii"])
        for error in errores:
            escritor.writerow([error.numero_fila, error.motivo, error.contenido_sanitizado])
        return salida.getvalue()

    def _leer_archivo_demanda(
        self,
        nombre_archivo: str,
        contenido: bytes,
    ) -> tuple[list[str], list[dict[str, str]]]:
        nombre_lower = (nombre_archivo or "").lower()
        if nombre_lower.endswith(".xlsx"):
            return _leer_filas_xlsx(contenido)
        if nombre_lower.endswith(".csv"):
            return _leer_filas_csv(contenido)
        raise ErrorValidacionEntrada("Formato no soportado. Carga un archivo CSV o XLSX.")

    def _procesar_filas_demanda(
        self,
        escenario: EscenarioRespuesta,
        filas: list[dict[str, str]],
        proyectar_nodo_vial: bool,
    ) -> tuple[list[PasajeroAnonimizado], list[FilaErrorDemanda]]:
        turnos_validos = {turno.turno_id.upper(): turno.turno_id for turno in escenario.turnos}
        turno_defecto = escenario.turnos[0].turno_id
        pasajeros: list[PasajeroAnonimizado] = []
        errores: list[FilaErrorDemanda] = []
        for indice, fila in enumerate(filas, start=2):
            resultado, error = self._validar_y_anonimizar_fila(
                escenario=escenario,
                numero_fila=indice,
                fila=fila,
                turnos_validos=turnos_validos,
                turno_defecto=turno_defecto,
                proyectar_nodo_vial=proyectar_nodo_vial,
            )
            if error is not None:
                errores.append(error)
            elif resultado is not None:
                pasajeros.append(resultado)
        return (pasajeros, errores)

    def _validar_y_anonimizar_fila(
        self,
        escenario: EscenarioRespuesta,
        numero_fila: int,
        fila: dict[str, str],
        turnos_validos: dict[str, str],
        turno_defecto: str,
        proyectar_nodo_vial: bool,
    ) -> tuple[PasajeroAnonimizado | None, FilaErrorDemanda | None]:
        fila_norm = {
            normalizar_nombre_columna(clave): valor
            for clave, valor in fila.items()
            if not self._detector_privacidad.es_columna_pii(clave)
        }
        lat_texto = _buscar_valor_fila(fila_norm, COLUMNAS_LAT)
        lon_texto = _buscar_valor_fila(fila_norm, COLUMNAS_LON)
        coords = self._parsear_coordenadas(lat_texto, lon_texto, escenario)
        if isinstance(coords, str):
            return (
                None,
                FilaErrorDemanda(
                    numero_fila=numero_fila,
                    motivo=coords,
                    contenido_sanitizado=(
                        f"lat={lat_texto},lon={lon_texto},"
                        f"turno={_buscar_valor_fila(fila_norm, COLUMNAS_TURNO)},"
                        f"colonia={_buscar_valor_fila(fila_norm, COLUMNAS_COLONIA)}"
                    ),
                ),
            )
        lat_valor, lon_valor = coords
        if proyectar_nodo_vial:
            lat_valor, lon_valor = proyectar_a_nodo_vial(lat_valor, lon_valor)
        identificador = _buscar_valor_fila(fila_norm, COLUMNAS_ID) or f"FILA-{numero_fila}"
        turno_crudo = _buscar_valor_fila(fila_norm, COLUMNAS_TURNO).upper()
        turno_id = turnos_validos.get(turno_crudo, turno_defecto)
        token = self._detector_privacidad.generar_token_pasajero(
            str(escenario.escenario_id),
            f"{identificador}:{numero_fila}",
        )
        return (
            PasajeroAnonimizado(
                token_pasajero=token,
                escenario_id=escenario.escenario_id,
                turno_id=turno_id,
                latitud_nodo=lat_valor,
                longitud_nodo=lon_valor,
            ),
            None,
        )

    def _parsear_coordenadas(
        self,
        lat_texto: str,
        lon_texto: str,
        escenario: EscenarioRespuesta,
    ) -> tuple[float, float] | str:
        try:
            latitud = float(lat_texto)
            longitud = float(lon_texto)
        except ValueError:
            return "Coordenadas faltantes o no numericas."
        if not (-90.0 <= latitud <= 90.0 and -180.0 <= longitud <= 180.0):
            return "Coordenadas fuera de rango geografico valido."
        distancia = calcular_distancia_haversine_metros(
            latitud,
            longitud,
            escenario.ubicacion_destino.latitud,
            escenario.ubicacion_destino.longitud,
        )
        if distancia > RADIO_POLIGONO_MAXIMO_METROS:
            return "Coordenada fuera del poligono operativo regional (> 120 km de la sede)."
        return (round(latitud, 6), round(longitud, 6))

    def _construir_respuesta_ingesta(
        self,
        escenario_id: UUID,
        total_filas: int,
        pasajeros: list[PasajeroAnonimizado],
        errores: list[FilaErrorDemanda],
        columnas_pii: list[str],
        proyectar_nodo_vial: bool,
    ) -> RespuestaIngestaDemanda:
        conteo_turnos = Counter(pax.turno_id for pax in pasajeros)
        url_errores = f"/api/v1/scenarios/{escenario_id}/demand/errors" if errores else None
        return RespuestaIngestaDemanda(
            escenario_id=escenario_id,
            total_filas_recibidas=total_filas,
            pasajeros_validos_ingestados=len(pasajeros),
            filas_invalidas_aisladas=len(errores),
            url_reporte_errores=url_errores,
            columnas_pii_eliminadas=columnas_pii,
            cumplimiento_privacidad=CumplimientoPrivacidad(
                cumple_arco=True,
                ids_tokenizados=True,
                proyectado_nodo_vial=proyectar_nodo_vial,
            ),
            demanda_por_turno=[
                DemandaPorTurno(turno_id=turno, cantidad_pasajeros=cantidad)
                for turno, cantidad in sorted(conteo_turnos.items())
            ],
            puntos_mapa_calor=[
                PuntoMapaCalor(
                    token_pasajero=pax.token_pasajero,
                    turno_id=pax.turno_id,
                    ubicacion_nodo=PuntoGeografico(
                        latitud=pax.latitud_nodo,
                        longitud=pax.longitud_nodo,
                    ),
                )
                for pax in pasajeros
            ],
        )
