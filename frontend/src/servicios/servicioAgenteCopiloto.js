import { ejecutarPeticion } from './clienteHttp.js';
import {
  esquemaRespuestaCasoTraxion,
  esquemaRespuestaChatAgente,
} from './esquemasAgenteCopiloto.js';

const validarDatos = (esquema, datos) => {
  const resultado = esquema.safeParse(datos);
  if (!resultado.success) {
    throw new Error('La respuesta del agente no coincide con el contrato esperado.');
  }
  return resultado.data;
};

const construirAccion = (accion) => {
  if (!accion) {
    return null;
  }
  return { type: accion.tipo, row: accion.fila ?? null, value: accion.valor ?? null };
};

export async function conversarConAgenteApi(token, escenarioId, { mensaje, accion }, senal) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/agent/chat`,
    metodo: 'POST',
    token,
    cuerpo: { message: mensaje || null, action: construirAccion(accion) },
    senalExterna: senal,
  });
  return validarDatos(esquemaRespuestaChatAgente, datos);
}

export async function ejecutarCasoTraxionApi(token) {
  const datos = await ejecutarPeticion({ ruta: '/demo/caso-traxion', metodo: 'POST', token });
  return validarDatos(esquemaRespuestaCasoTraxion, datos);
}
