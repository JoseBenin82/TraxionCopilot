import { z } from 'zod';

const validarUrlHttpSegura = (valor) => {
  try {
    const analizada = new URL(valor);
    const protocoloPermitido = analizada.protocol === 'http:' || analizada.protocol === 'https:';
    const sinCredenciales = !analizada.username && !analizada.password;
    return protocoloPermitido && sinCredenciales;
  } catch {
    return false;
  }
};

// Ruta relativa al mismo origen (p. ej. /api/v1), usada cuando un proxy inverso sirve la API.
const esRutaMismoOrigen = (valor) => /^\/(?!\/)[^\s]*$/.test(valor);

const esquemaEntorno = z.object({
  VITE_URL_BASE_API: z
    .string()
    .min(1, 'VITE_URL_BASE_API es obligatoria.')
    .refine(
      (valor) => esRutaMismoOrigen(valor) || validarUrlHttpSegura(valor),
      'VITE_URL_BASE_API debe ser una ruta /api/v1 o una URL http/https sin credenciales.'
    ),
  VITE_TIEMPO_ESPERA_API_MS: z.coerce.number().int().min(2000).max(120000),
  VITE_URL_MOSAICO_MAPA: z
    .string()
    .min(1, 'VITE_URL_MOSAICO_MAPA es obligatoria.')
    .refine(
      (valor) => validarUrlHttpSegura(valor.replace(/\{[sxyz]\}/g, 'a')),
      'VITE_URL_MOSAICO_MAPA debe ser una URL http/https valida.'
    ),
  VITE_ATRIBUCION_MAPA: z.string().min(1),
  VITE_HABILITAR_SELECTOR_ROL_DEMO: z.string().transform((valor) => valor.toLowerCase() === 'true'),
  VITE_LATITUD_INICIAL_MAPA: z.coerce.number().min(-90).max(90),
  VITE_LONGITUD_INICIAL_MAPA: z.coerce.number().min(-180).max(180),
  VITE_ZOOM_INICIAL_MAPA: z.coerce.number().int().min(4).max(19),
});

const resultado = esquemaEntorno.safeParse(import.meta.env);

if (!resultado.success) {
  const detalle = resultado.error.issues
    .map((problema) => `${problema.path.join('.')}: ${problema.message}`)
    .join('; ');
  throw new Error(`Configuracion de entorno invalida en frontend: ${detalle}`);
}

export const ENTORNO = Object.freeze({
  urlBaseApi: resultado.data.VITE_URL_BASE_API.replace(/\/+$/, ''),
  tiempoEsperaApiMs: resultado.data.VITE_TIEMPO_ESPERA_API_MS,
  urlMosaicoMapa: resultado.data.VITE_URL_MOSAICO_MAPA,
  atribucionMapa: resultado.data.VITE_ATRIBUCION_MAPA,
  habilitarSelectorRolDemo: resultado.data.VITE_HABILITAR_SELECTOR_ROL_DEMO,
  latitudInicialMapa: resultado.data.VITE_LATITUD_INICIAL_MAPA,
  longitudInicialMapa: resultado.data.VITE_LONGITUD_INICIAL_MAPA,
  zoomInicialMapa: resultado.data.VITE_ZOOM_INICIAL_MAPA,
});
