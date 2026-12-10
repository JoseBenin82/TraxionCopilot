const ESTADOS_APROBADOS = ['APROBADO', 'PUBLICADO_TAAS'];

const REGLAS_DE_COMPLETITUD = {
  1: (f) => Boolean(f.resultadoDemanda || (f.escenarioActivo?.total_passengers || 0) > 0),
  2: (f) => Boolean(f.asignacionPlantilla || f.escenarioActivo?.template_id),
  3: (f) => Boolean(f.auditoriaAsIs),
  4: (f) => f.reglasIa.some((regla) => regla.validation_status === 'CONFIRMADA'),
  5: (f) => f.rutasOptimizadas.length > 0,
  6: (f) => ESTADOS_APROBADOS.includes(f.escenarioActivo?.status),
  7: (f) => Boolean(f.tableroImpacto),
  8: (f) => Boolean(f.resultadoPublicacion) || f.escenarioActivo?.status === 'PUBLICADO_TAAS',
};

/** Devuelve el conjunto de ids de etapa concluidas segun el estado del flujo. */
export function calcularEtapasCompletadas(flujo) {
  const completadas = new Set();
  Object.entries(REGLAS_DE_COMPLETITUD).forEach(([id, estaCompleta]) => {
    if (estaCompleta(flujo)) {
      completadas.add(Number(id));
    }
  });
  return completadas;
}
