import Icono from './Icono.jsx';

export const TAMANOS_PAGINA = [10, 20, 50, 100];

function BotonPagina({ etiqueta, icono, deshabilitado, alPulsar }) {
  return (
    <button
      type="button"
      className="boton-icono boton-pagina"
      aria-label={etiqueta}
      title={etiqueta}
      disabled={deshabilitado}
      onClick={alPulsar}
    >
      <Icono nombre={icono} />
    </button>
  );
}

/**
 * Paginador atomico: no conoce los datos, solo el total y la pagina actual.
 * La pagina es 1-indexada.
 */
export default function Paginador({
  total,
  pagina,
  tamanoPagina,
  alCambiarPagina,
  alCambiarTamano,
  tamanos = TAMANOS_PAGINA,
  idControl = 'paginador',
}) {
  const totalPaginas = Math.max(1, Math.ceil(total / tamanoPagina));
  const desde = total === 0 ? 0 : (pagina - 1) * tamanoPagina + 1;
  const hasta = Math.min(pagina * tamanoPagina, total);
  const enPrimera = pagina <= 1;
  const enUltima = pagina >= totalPaginas;

  return (
    <nav className="paginador" aria-label="Paginación">
      <div className="paginador-tamano">
        <label htmlFor={`${idControl}-tamano`}>Filas por página</label>
        <select
          id={`${idControl}-tamano`}
          value={tamanoPagina}
          onChange={(evento) => alCambiarTamano(Number(evento.target.value))}
        >
          {tamanos.map((tamano) => (
            <option key={tamano} value={tamano}>
              {tamano}
            </option>
          ))}
        </select>
      </div>

      <span className="paginador-rango" aria-live="polite">
        {desde}–{hasta} de {total}
      </span>

      <div className="paginador-botones">
        <BotonPagina
          etiqueta="Primera página"
          icono="chevrons-left"
          deshabilitado={enPrimera}
          alPulsar={() => alCambiarPagina(1)}
        />
        <BotonPagina
          etiqueta="Página anterior"
          icono="chevron-left"
          deshabilitado={enPrimera}
          alPulsar={() => alCambiarPagina(pagina - 1)}
        />
        <span className="paginador-pagina">
          Página {pagina} de {totalPaginas}
        </span>
        <BotonPagina
          etiqueta="Página siguiente"
          icono="chevron-right"
          deshabilitado={enUltima}
          alPulsar={() => alCambiarPagina(pagina + 1)}
        />
        <BotonPagina
          etiqueta="Última página"
          icono="chevrons-right"
          deshabilitado={enUltima}
          alPulsar={() => alCambiarPagina(totalPaginas)}
        />
      </div>
    </nav>
  );
}
