import { useRef } from 'react';
import Icono from '../ui/Icono.jsx';

const TECLAS_NAVEGACION = ['ArrowLeft', 'ArrowRight', 'Home', 'End'];

function calcularIndiceDestino(tecla, indiceActual, total) {
  if (tecla === 'Home') {
    return 0;
  }
  if (tecla === 'End') {
    return total - 1;
  }
  const paso = tecla === 'ArrowRight' ? 1 : -1;
  return (indiceActual + paso + total) % total;
}

/**
 * Lista de pestanas (WAI-ARIA tablist). Solo presenta y notifica la seleccion.
 */
export default function TabIndex({ tabs, idActiva, alSeleccionar, etiqueta }) {
  const referencias = useRef({});

  const manejarTeclado = (evento, indice) => {
    if (!TECLAS_NAVEGACION.includes(evento.key)) {
      return;
    }
    evento.preventDefault();
    const destino = tabs[calcularIndiceDestino(evento.key, indice, tabs.length)];
    alSeleccionar(destino.id);
    referencias.current[destino.id]?.focus();
  };

  return (
    <div className="tab-indice" role="tablist" aria-label={etiqueta}>
      {tabs.map((tab, indice) => {
        const estaActiva = tab.id === idActiva;
        return (
          <button
            key={tab.id}
            ref={(nodo) => {
              referencias.current[tab.id] = nodo;
            }}
            type="button"
            role="tab"
            id={`tab-${tab.id}`}
            aria-selected={estaActiva}
            aria-controls={`panel-${tab.id}`}
            tabIndex={estaActiva ? 0 : -1}
            className={`tab-boton ${estaActiva ? 'activa' : ''}`}
            onClick={() => alSeleccionar(tab.id)}
            onKeyDown={(evento) => manejarTeclado(evento, indice)}
          >
            {tab.icono && <Icono nombre={tab.icono} tamano={16} />}
            {tab.etiqueta}
          </button>
        );
      })}
    </div>
  );
}
