import { useCallback, useEffect, useRef, useState } from 'react';
import {
  conversarConAgenteApi,
  ejecutarCasoTraxionApi,
} from '../servicios/servicioAgenteCopiloto.js';
import { ACCIONES_AGENTE } from '../servicios/esquemasAgenteCopiloto.js';

const AUTOR_PLANEADOR = 'planeador';
const AUTOR_AGENTE = 'agente';

const ETIQUETAS_ACCION = Object.freeze({
  [ACCIONES_AGENTE.usarColonia]: 'Usar la colonia como ubicación aproximada',
  [ACCIONES_AGENTE.excluir]: 'Excluir el registro para el coordinador',
});

const describirTurnoPlaneador = ({ mensaje, accion }) => {
  if (!accion) {
    return mensaje;
  }
  if (accion.tipo === ACCIONES_AGENTE.darDireccion) {
    return `Dirección enviada para la fila ${accion.fila}. Solo se guardan las coordenadas.`;
  }
  if (accion.tipo === ACCIONES_AGENTE.responderDato) {
    return accion.valor;
  }
  return `${ETIQUETAS_ACCION[accion.tipo]} (fila ${accion.fila}).`;
};

const solicitarTurno = async (token, escenarioId, turno, senal) => {
  try {
    return { datos: await conversarConAgenteApi(token, escenarioId, turno, senal) };
  } catch (error) {
    return { error: error?.message || 'El agente no pudo responder.' };
  }
};

export function useChatCopiloto(token, escenarioActivoId) {
  const [escenarioDemoId, setEscenarioDemoId] = useState(null);
  const [mensajes, setMensajes] = useState([]);
  const [respuesta, setRespuesta] = useState(null);
  const [casoTraxion, setCasoTraxion] = useState(null);
  const [estaEscribiendo, setEstaEscribiendo] = useState(false);
  const [errorChat, setErrorChat] = useState('');
  const contadorMensajes = useRef(0);

  const escenarioId = escenarioDemoId || escenarioActivoId || null;

  const agregarMensaje = useCallback((autor, texto) => {
    contadorMensajes.current += 1;
    const nuevo = { id: contadorMensajes.current, autor, texto };
    setMensajes((anteriores) => [...anteriores, nuevo]);
  }, []);

  const conversar = useCallback(
    async (turno, senal = null) => {
      if (!token || !escenarioId) {
        return;
      }
      setEstaEscribiendo(true);
      setErrorChat('');
      const resultado = await solicitarTurno(token, escenarioId, turno, senal);
      if (senal?.aborted) {
        return;
      }
      setEstaEscribiendo(false);
      if (resultado.error) {
        setErrorChat(resultado.error);
        return;
      }
      setRespuesta(resultado.datos);
      agregarMensaje(AUTOR_AGENTE, resultado.datos.assistant_message);
    },
    [token, escenarioId, agregarMensaje]
  );

  useEffect(() => {
    const controlador = new AbortController();
    setMensajes([]);
    setRespuesta(null);
    conversar({}, controlador.signal);
    return () => controlador.abort();
  }, [conversar]);

  const enviarTurno = useCallback(
    async (turno) => {
      agregarMensaje(AUTOR_PLANEADOR, describirTurnoPlaneador(turno));
      await conversar(turno);
    },
    [agregarMensaje, conversar]
  );

  const enviarMensaje = useCallback(
    (texto) => enviarTurno({ mensaje: texto.trim() }),
    [enviarTurno]
  );

  const enviarAccion = useCallback(
    (tipo, fila = null, valor = null) => enviarTurno({ accion: { tipo, fila, valor } }),
    [enviarTurno]
  );

  const ejecutarCasoTraxion = useCallback(async () => {
    if (!token) {
      return;
    }
    setEstaEscribiendo(true);
    setErrorChat('');
    try {
      const datos = await ejecutarCasoTraxionApi(token);
      setCasoTraxion(datos);
      setEscenarioDemoId(datos.scenario_id);
    } catch (error) {
      setErrorChat(error?.message || 'No se pudo ejecutar el Caso Traxión.');
    } finally {
      setEstaEscribiendo(false);
    }
  }, [token]);

  const volverAlEscenarioActivo = useCallback(() => {
    setEscenarioDemoId(null);
    setCasoTraxion(null);
  }, []);

  return {
    escenarioId,
    esEscenarioDemo: Boolean(escenarioDemoId),
    mensajes,
    respuesta,
    casoTraxion,
    estaEscribiendo,
    errorChat,
    enviarMensaje,
    enviarAccion,
    ejecutarCasoTraxion,
    volverAlEscenarioActivo,
    limpiarError: () => setErrorChat(''),
  };
}
