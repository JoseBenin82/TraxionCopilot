import { z } from 'zod';
import { ejecutarPeticion } from './clienteHttp.js';
import {
  esquemaAjusteManual,
  esquemaAsignarPlantilla,
  esquemaAuditoriaAsIs,
  esquemaDecisionRuta,
  esquemaEscenario,
  esquemaExcepcionPlantilla,
  esquemaExplicacionRutas,
  esquemaKpisServicio,
  esquemaListaEscenarios,
  esquemaPlanRuta,
  esquemaPlantilla,
  esquemaPublicacionTaas,
  esquemaRegistroAuditoria,
  esquemaReglaParseada,
  esquemaRespuestaDemanda,
  esquemaRespuestaOptimizar,
  esquemaRespuestaParsearReglas,
  esquemaSalud,
  esquemaTableroImpacto,
  esquemaTokenAuth,
} from './esquemasApi.js';

const validarDatos = (esquema, datos) => {
  const resultado = esquema.safeParse(datos);
  if (!resultado.success) {
    throw new Error('La respuesta de la API no coincide con el contrato esperado.');
  }
  return resultado.data;
};

export async function consultarSaludServicio(senal) {
  const datos = await ejecutarPeticion({ ruta: '/health', senalExterna: senal });
  return validarDatos(esquemaSalud, datos);
}

export async function solicitarTokenRbac(usuarioId, rol, nombreMostrar, senal) {
  const datos = await ejecutarPeticion({
    ruta: '/auth/token',
    metodo: 'POST',
    cuerpo: { actor_id: usuarioId, role: rol, display_name: nombreMostrar },
    senalExterna: senal,
  });
  return validarDatos(esquemaTokenAuth, datos);
}

export async function listarEscenariosApi(token) {
  const datos = await ejecutarPeticion({ ruta: '/scenarios?limit=50', token });
  return validarDatos(esquemaListaEscenarios, datos);
}

export async function crearEscenarioApi(token, cargaEscenario) {
  const datos = await ejecutarPeticion({
    ruta: '/scenarios',
    metodo: 'POST',
    token,
    cuerpo: cargaEscenario,
  });
  return validarDatos(esquemaEscenario, datos);
}

export async function obtenerEscenarioApi(token, escenarioId) {
  const datos = await ejecutarPeticion({ ruta: `/scenarios/${escenarioId}`, token });
  return validarDatos(esquemaEscenario, datos);
}

export async function cargarDemandaApi(token, escenarioId, archivo, proyectarNodoVial) {
  const formulario = new FormData();
  formulario.append('file', archivo);
  formulario.append('snap_to_road_node', String(proyectarNodoVial));
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/demand`,
    metodo: 'POST',
    token,
    cuerpo: formulario,
    esFormulario: true,
  });
  return validarDatos(esquemaRespuestaDemanda, datos);
}

export async function descargarErroresDemandaCsvApi(token, escenarioId) {
  return ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/demand/errors`,
    token,
    comoTexto: true,
  });
}

export async function listarPlantillasApi(token) {
  const datos = await ejecutarPeticion({ ruta: '/templates', token });
  return validarDatos(z.array(esquemaPlantilla), datos);
}

export async function asignarPlantillaApi(token, escenarioId, carga) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/template`,
    metodo: 'PUT',
    token,
    cuerpo: carga,
  });
  return validarDatos(esquemaAsignarPlantilla, datos);
}

export async function aprobarExcepcionPlantillaApi(
  token,
  escenarioId,
  excepcionId,
  aprobada,
  justificacion
) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/template/exceptions/${excepcionId}/approve`,
    metodo: 'POST',
    token,
    cuerpo: { approved: aprobada, justification: justificacion },
  });
  return validarDatos(esquemaExcepcionPlantilla, datos);
}

export async function auditarRutasAsIsApi(token, escenarioId, cargaJson) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/audit-as-is`,
    metodo: 'POST',
    token,
    cuerpo: cargaJson,
  });
  return validarDatos(esquemaAuditoriaAsIs, datos);
}

export async function auditarRutasAsIsArchivoApi(token, escenarioId, archivo) {
  const formulario = new FormData();
  formulario.append('file', archivo);
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/audit-as-is`,
    metodo: 'POST',
    token,
    cuerpo: formulario,
    esFormulario: true,
  });
  return validarDatos(esquemaAuditoriaAsIs, datos);
}

export async function parsearReglasIaApi(token, escenarioId, instruccion) {
  const datos = await ejecutarPeticion({
    ruta: '/parse-rules',
    metodo: 'POST',
    token,
    cuerpo: { scenario_id: escenarioId, natural_language_instruction: instruccion },
  });
  return validarDatos(esquemaRespuestaParsearReglas, datos);
}

export async function listarReglasEscenarioApi(token, escenarioId) {
  const datos = await ejecutarPeticion({ ruta: `/scenarios/${escenarioId}/rules`, token });
  return validarDatos(z.array(esquemaReglaParseada), datos);
}

export async function confirmarReglaIaApi(token, escenarioId, reglaId) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/rules/${reglaId}/confirm`,
    metodo: 'POST',
    token,
  });
  return validarDatos(esquemaReglaParseada, datos);
}

export async function optimizarRutasApi(token, cargaOptimizacion) {
  const datos = await ejecutarPeticion({
    ruta: '/optimize-routes',
    metodo: 'POST',
    token,
    cuerpo: cargaOptimizacion,
  });
  return validarDatos(esquemaRespuestaOptimizar, datos);
}

export async function listarRutasEscenarioApi(token, escenarioId) {
  const datos = await ejecutarPeticion({ ruta: `/scenarios/${escenarioId}/routes`, token });
  return validarDatos(z.array(esquemaPlanRuta), datos);
}

export async function explicarRutasIaApi(token, escenarioId) {
  const datos = await ejecutarPeticion({
    ruta: '/explain-route',
    metodo: 'POST',
    token,
    cuerpo: { scenario_id: escenarioId, language: 'es-MX' },
  });
  return validarDatos(esquemaExplicacionRutas, datos);
}

export async function ajustarParadasManualApi(token, escenarioId, rutaId, paradas) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/routes/${rutaId}/stops`,
    metodo: 'PATCH',
    token,
    cuerpo: { stops: paradas },
  });
  return validarDatos(esquemaAjusteManual, datos);
}

export async function registrarDecisionRutaApi(
  token,
  escenarioId,
  rutaId,
  decision,
  motivoRechazo,
  notas
) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/routes/${rutaId}/decision`,
    metodo: 'POST',
    token,
    cuerpo: {
      decision,
      rejection_reason: decision === 'RECHAZADA' ? motivoRechazo : null,
      notes: notas || null,
    },
  });
  return validarDatos(esquemaDecisionRuta, datos);
}

export async function aprobarEscenarioApi(token, escenarioId, comentarios) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/approve`,
    metodo: 'POST',
    token,
    cuerpo: { comments: comentarios || null },
  });
  return validarDatos(esquemaEscenario, datos);
}

export async function obtenerTableroImpactoApi(token, escenarioId) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/impact-dashboard`,
    token,
  });
  return validarDatos(esquemaTableroImpacto, datos);
}

export async function descargarReporteImpactoApi(token, escenarioId, formato) {
  return ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/impact-report?format=${formato}`,
    token,
    comoTexto: true,
  });
}

export async function descargarManifiestoApi(token, escenarioId, formato) {
  return ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/export/manifest?format=${formato}`,
    token,
    comoTexto: true,
  });
}

export async function descargarGeojsonApi(token, escenarioId) {
  return ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/export/geojson`,
    token,
    comoTexto: true,
  });
}

export async function descargarResumenFlotaApi(token, escenarioId, formato) {
  return ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/export/fleet-summary?format=${formato}`,
    token,
    comoTexto: true,
  });
}

export async function publicarTaasApi(token, escenarioId, sistemasDestino) {
  const datos = await ejecutarPeticion({
    ruta: `/scenarios/${escenarioId}/publish-taas`,
    metodo: 'POST',
    token,
    cuerpo: { target_systems: sistemasDestino },
  });
  return validarDatos(esquemaPublicacionTaas, datos);
}

export async function consultarBitacoraApi(token, escenarioId = null) {
  // 200 es el maximo que acepta el backend (rutas/gobernanza.py).
  const consulta = escenarioId ? `?scenario_id=${escenarioId}&limit=200` : '?limit=200';
  const datos = await ejecutarPeticion({ ruta: `/audit-logs${consulta}`, token });
  return validarDatos(z.array(esquemaRegistroAuditoria), datos);
}

export async function consultarKpisServicioApi(token) {
  const datos = await ejecutarPeticion({ ruta: '/kpis/service', token });
  return validarDatos(esquemaKpisServicio, datos);
}
