import TabIndex from './TabIndex.jsx';
import { useTabStore } from './TabStore.js';
import TabViewport from './TabViewport.jsx';

/**
 * Orquesta el montaje de la vista actual. No conoce el contenido de las vistas.
 *
 * tabs: [{ id, etiqueta, render }]
 * store: instancia creada con crearTabStore
 * alActivarTab: se invoca cuando el usuario elige una pestana (opcional)
 */
export default function TabTemplate({ tabs, store, etiqueta, alActivarTab }) {
  const idActiva = useTabStore(store, (estado) => estado.idActiva);
  const seleccionar = useTabStore(store, (estado) => estado.seleccionar);
  const tabActiva = tabs.find((tab) => tab.id === idActiva) ?? tabs[0];

  const manejarSeleccion = (id) => {
    seleccionar(id);
    if (alActivarTab) {
      alActivarTab(id);
    }
  };

  return (
    <div className="tab-template">
      <TabIndex
        tabs={tabs}
        idActiva={tabActiva.id}
        alSeleccionar={manejarSeleccion}
        etiqueta={etiqueta}
      />
      <TabViewport tab={tabActiva} />
    </div>
  );
}
