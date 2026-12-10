import { BeatLoader, ClipLoader } from 'react-spinners';

/** Indicador giratorio pequeno para botones y estados en linea. */
export function CargadorEnLinea({ color = 'currentColor', tamano = 14 }) {
  return <ClipLoader color={color} size={tamano} speedMultiplier={0.9} aria-hidden="true" />;
}

/** Barra de progreso indeterminada para operaciones largas del flujo. */
export function BarraProgreso({ activa }) {
  return (
    <div
      className={`barra-progreso ${activa ? 'activa' : ''}`}
      role="progressbar"
      aria-hidden={!activa}
      aria-label="Procesando"
    />
  );
}

/** Puntos animados, p. ej. para indicar que el agente esta escribiendo. */
export function CargadorPuntos({ color = '#64748b' }) {
  return <BeatLoader color={color} size={7} speedMultiplier={0.8} aria-hidden="true" />;
}
