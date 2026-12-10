import { useMemo, useState } from 'react';

/**
 * Ordena por un campo de fecha y pagina una lista en memoria.
 * La pagina se ajusta sola si la lista o el tamano cambian y quedaria fuera de rango.
 */
export function usePaginacion(elementos, obtenerFecha, tamanoInicial = 10) {
  const [paginaSolicitada, setPaginaSolicitada] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(tamanoInicial);
  const [orden, setOrden] = useState('desc');

  const ordenados = useMemo(() => {
    const signo = orden === 'asc' ? 1 : -1;
    return [...elementos].sort(
      (a, b) => signo * (new Date(obtenerFecha(a)) - new Date(obtenerFecha(b)))
    );
  }, [elementos, obtenerFecha, orden]);

  const totalPaginas = Math.max(1, Math.ceil(ordenados.length / tamanoPagina));
  const pagina = Math.min(paginaSolicitada, totalPaginas);
  const visibles = ordenados.slice((pagina - 1) * tamanoPagina, pagina * tamanoPagina);

  return {
    visibles,
    total: ordenados.length,
    pagina,
    tamanoPagina,
    orden,
    cambiarPagina: setPaginaSolicitada,
    cambiarTamano: (tamano) => {
      setTamanoPagina(tamano);
      setPaginaSolicitada(1);
    },
    alternarOrden: () => {
      setOrden((actual) => (actual === 'asc' ? 'desc' : 'asc'));
      setPaginaSolicitada(1);
    },
  };
}
