import PanelGobernanzaTrl5 from '../componentes/PanelGobernanzaTrl5.jsx';
import { BarraProgreso } from '../componentes/ui/Cargador.jsx';
import { EsqueletoMonitor } from '../componentes/ui/Esqueletos.jsx';

/** Vista 2: Monitor de Gobernanza y KPIs TRL 5. */
export default function VistaGobernanzaTrl5({ flujo }) {
  return (
    <>
      <BarraProgreso activa={flujo.estaCargando} />
      <main className="area-trabajo" aria-busy={flujo.estaCargando}>
        {flujo.kpisServicio ? (
          <div className="transicion-entrada">
            <PanelGobernanzaTrl5
              kpisServicio={flujo.kpisServicio}
              bitacoraAuditoria={flujo.bitacoraAuditoria}
              estaCargando={flujo.estaCargando}
              alActualizar={flujo.cargarGobernanza}
            />
          </div>
        ) : (
          <EsqueletoMonitor />
        )}
      </main>
    </>
  );
}
