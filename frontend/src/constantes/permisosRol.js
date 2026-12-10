import { ETAPAS_FLUJO } from './catalogos.js';

const TODAS_LAS_ETAPAS = ETAPAS_FLUJO.map((etapa) => etapa.id);

/**
 * Matriz de visibilidad por rol. Refleja los permisos que aplica el backend
 * (backend/aplicacion/rutas/*): la interfaz solo oculta lo que la API rechazaria.
 *
 * - etapas: etapas del flujo Trax Router visibles para el rol.
 * - puedeEditar: crear escenarios, cargar demanda y operar el flujo (rutas de planeacion).
 * - verMonitor: pestana Monitor de gobernanza.
 * - verAgente: widget del Agente Copiloto (el endpoint /agent/chat excluye algunos roles).
 * - aviso: mensaje informativo cuando la vista es de solo consulta o limitada.
 */
export const PERMISOS_POR_ROL = {
  PLANEADOR: {
    etapas: TODAS_LAS_ETAPAS,
    puedeEditar: true,
    verMonitor: true,
    verAgente: true,
    aviso: '',
  },
  SUPERVISOR: {
    etapas: TODAS_LAS_ETAPAS,
    puedeEditar: true,
    verMonitor: true,
    verAgente: true,
    aviso: '',
  },
  ADMIN_TAAS: {
    etapas: TODAS_LAS_ETAPAS,
    puedeEditar: true,
    verMonitor: true,
    verAgente: true,
    aviso: '',
  },
  FUNDACION_TRAXION: {
    etapas: [1, 2, 3, 4, 5, 6, 7],
    puedeEditar: true,
    verMonitor: true,
    verAgente: false,
    aviso:
      'Modo Movilidad con Causa: puedes planear y aprobar rutas. La publicacion TaaS y el Agente Copiloto no estan disponibles para este rol.',
  },
  COMERCIAL_CSO: {
    etapas: [1, 7],
    puedeEditar: false,
    verMonitor: true,
    verAgente: false,
    aviso:
      'Vista de consulta: selecciona un escenario y revisa el tablero financiero, de emisiones y de rutas EV. Este rol no modifica escenarios.',
  },
  SISTEMA_EXTERNO: {
    etapas: [1, 8],
    puedeEditar: false,
    verMonitor: false,
    verAgente: false,
    aviso:
      'Vista de integracion: selecciona un escenario aprobado para descargar manifiestos y geocercas o publicarlo via REST.',
  },
};

const PERMISOS_POR_DEFECTO = PERMISOS_POR_ROL.PLANEADOR;

export function obtenerPermisosRol(rol) {
  return PERMISOS_POR_ROL[rol] ?? PERMISOS_POR_DEFECTO;
}

export function etapasVisiblesRol(rol) {
  return ETAPAS_FLUJO.filter((etapa) => obtenerPermisosRol(rol).etapas.includes(etapa.id));
}

export function etapaPermitida(rol, etapa) {
  return obtenerPermisosRol(rol).etapas.includes(etapa);
}

export function primeraEtapaRol(rol) {
  return obtenerPermisosRol(rol).etapas[0];
}

/** Siguiente etapa visible despues de `desde`, o null si el rol no tiene una. */
export function siguienteEtapaRol(rol, desde) {
  return obtenerPermisosRol(rol).etapas.find((etapa) => etapa > desde) ?? null;
}
