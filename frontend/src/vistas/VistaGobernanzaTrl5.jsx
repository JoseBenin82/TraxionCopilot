import PanelGobernanzaTrl5 from '../componentes/PanelGobernanzaTrl5.jsx';

/** Vista 2: Monitor de Gobernanza y KPIs TRL 5. */
export default function VistaGobernanzaTrl5({ flujo }) {
  return (
    <main className="area-trabajo">
      <PanelGobernanzaTrl5
        kpisServicio={flujo.kpisServicio}
        bitacoraAuditoria={flujo.bitacoraAuditoria}
        estaCargando={flujo.estaCargando}
        alActualizar={flujo.cargarGobernanza}
      />
    </main>
  );
}
