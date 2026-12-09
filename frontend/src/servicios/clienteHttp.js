import { ENTORNO } from '../configuracion/entorno.js';

export class ErrorSolicitudApi extends Error {
  constructor(mensaje, estadoHttp, codigo = 'ERROR_API', detalles = null) {
    super(mensaje);
    this.name = 'ErrorSolicitudApi';
    this.estadoHttp = estadoHttp;
    this.codigo = codigo;
    this.detalles = detalles;
  }
}

const construirEncabezados = (token, esFormulario) => {
  const encabezados = {};
  if (token) {
    encabezados.Authorization = `Bearer ${token}`;
  }
  if (!esFormulario) {
    encabezados['Content-Type'] = 'application/json';
  }
  return encabezados;
};

const serializarCuerpo = (cuerpo, esFormulario) => {
  if (!cuerpo) {
    return undefined;
  }
  return esFormulario ? cuerpo : JSON.stringify(cuerpo);
};

const normalizarErrorRed = (error) => {
  if (error instanceof ErrorSolicitudApi) {
    return error;
  }
  if (error?.name === 'AbortError') {
    return new ErrorSolicitudApi('Tiempo de espera agotado al contactar el backend.', 408);
  }
  return new ErrorSolicitudApi(
    'No se pudo conectar con la API de TraxCopilot. Verifica que el backend este en ejecucion.',
    0
  );
};

const analizarRespuestaError = async (respuesta) => {
  try {
    const cuerpo = await respuesta.json();
    const mensaje = cuerpo.message || `Error HTTP ${respuesta.status}`;
    return new ErrorSolicitudApi(mensaje, respuesta.status, cuerpo.code || 'ERROR_API', cuerpo);
  } catch {
    return new ErrorSolicitudApi(
      `Error de comunicacion con el servidor (${respuesta.status}).`,
      respuesta.status
    );
  }
};

const prepararControlador = (senalExterna) => {
  const controlador = new AbortController();
  const temporizador = setTimeout(() => controlador.abort(), ENTORNO.tiempoEsperaApiMs);
  const alAbortar = () => controlador.abort();
  if (senalExterna) {
    senalExterna.addEventListener('abort', alAbortar, { once: true });
  }
  const limpiar = () => {
    clearTimeout(temporizador);
    if (senalExterna) {
      senalExterna.removeEventListener('abort', alAbortar);
    }
  };
  return { senal: controlador.signal, limpiar };
};

const leerRespuestaExitosa = async (respuesta, comoTexto) => {
  if (!respuesta.ok) {
    throw await analizarRespuestaError(respuesta);
  }
  return comoTexto ? await respuesta.text() : await respuesta.json();
};

const OPCIONES_POR_DEFECTO = {
  metodo: 'GET',
  token: '',
  cuerpo: null,
  esFormulario: false,
  comoTexto: false,
  senalExterna: null,
};

export async function ejecutarPeticion(opcionesUsuario) {
  const opciones = { ...OPCIONES_POR_DEFECTO, ...opcionesUsuario };
  const { senal, limpiar } = prepararControlador(opciones.senalExterna);
  try {
    const respuesta = await fetch(`${ENTORNO.urlBaseApi}${opciones.ruta}`, {
      method: opciones.metodo,
      headers: construirEncabezados(opciones.token, opciones.esFormulario),
      body: serializarCuerpo(opciones.cuerpo, opciones.esFormulario),
      signal: senal,
    });
    return await leerRespuestaExitosa(respuesta, opciones.comoTexto);
  } catch (error) {
    throw normalizarErrorRed(error);
  } finally {
    limpiar();
  }
}
