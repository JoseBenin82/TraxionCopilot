import ContentLoader from 'react-content-loader';

const COLORES = { backgroundColor: '#e7edf5', foregroundColor: '#f6f8fb' };

/** Marcador de carga para el mapa mientras se descarga Leaflet. */
export function EsqueletoMapa() {
  return (
    <section className="tarjeta" aria-busy="true" aria-label="Cargando mapa">
      <ContentLoader
        viewBox="0 0 400 300"
        width="100%"
        height={420}
        preserveAspectRatio="none"
        {...COLORES}
      >
        <rect x="0" y="0" rx="4" ry="4" width="160" height="14" />
        <rect x="0" y="26" rx="10" ry="10" width="90" height="18" />
        <rect x="100" y="26" rx="10" ry="10" width="90" height="18" />
        <rect x="200" y="26" rx="10" ry="10" width="90" height="18" />
        <rect x="0" y="56" rx="8" ry="8" width="400" height="244" />
      </ContentLoader>
    </section>
  );
}

/** Marcador de carga para una tarjeta con metricas (tablero de impacto). */
export function EsqueletoTablero() {
  return (
    <section className="tarjeta" aria-busy="true" aria-label="Cargando tablero">
      <ContentLoader viewBox="0 0 400 150" width="100%" height={260} {...COLORES}>
        <rect x="0" y="0" rx="4" ry="4" width="180" height="12" />
        <rect x="0" y="24" rx="6" ry="6" width="94" height="56" />
        <rect x="102" y="24" rx="6" ry="6" width="94" height="56" />
        <rect x="204" y="24" rx="6" ry="6" width="94" height="56" />
        <rect x="306" y="24" rx="6" ry="6" width="94" height="56" />
        <rect x="0" y="92" rx="4" ry="4" width="400" height="10" />
        <rect x="0" y="110" rx="4" ry="4" width="340" height="10" />
        <rect x="0" y="128" rx="4" ry="4" width="380" height="10" />
      </ContentLoader>
    </section>
  );
}

/** Marcador de carga del Monitor: rejilla de KPIs y filas de bitacora. */
export function EsqueletoMonitor() {
  return (
    <section className="tarjeta" aria-busy="true" aria-label="Cargando monitor">
      <ContentLoader viewBox="0 0 400 190" width="100%" height={340} {...COLORES}>
        <rect x="0" y="0" rx="4" ry="4" width="200" height="12" />
        {[0, 1, 2].map((fila) =>
          [0, 1, 2].map((columna) => (
            <rect
              key={`${fila}-${columna}`}
              x={columna * 136}
              y={24 + fila * 40}
              rx="6"
              ry="6"
              width="128"
              height="32"
            />
          ))
        )}
        {[0, 1, 2, 3].map((fila) => (
          <rect key={fila} x="0" y={150 + fila * 10} rx="3" ry="3" width="400" height="6" />
        ))}
      </ContentLoader>
    </section>
  );
}
