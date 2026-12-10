/**
 * Grupos de KPIs coloreados por categoria (operacion, personas, gobernanza).
 * categorias: [{ id, titulo, metricas: [{ etiqueta, valor: (datos) => string }] }]
 * columnas: numero fijo de KPIs por fila; si se omite, se ajusta al ancho.
 */
export default function GruposKpi({ categorias, datos, columnas }) {
  const estiloRejilla = columnas
    ? { gridTemplateColumns: `repeat(${columnas}, minmax(0, 1fr))` }
    : undefined;

  return (
    <div className="grupos-kpi">
      {categorias.map((categoria) => (
        <section key={categoria.id} className={`grupo-kpi categoria-${categoria.id}`}>
          <h3 className="titulo-grupo-kpi">{categoria.titulo}</h3>
          <div className="rejilla-metricas" style={estiloRejilla}>
            {categoria.metricas.map((metrica) => (
              <div key={metrica.etiqueta} className="caja-metrica">
                <span className="etiqueta">{metrica.etiqueta}</span>
                <span className="valor">{metrica.valor(datos)}</span>
              </div>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
