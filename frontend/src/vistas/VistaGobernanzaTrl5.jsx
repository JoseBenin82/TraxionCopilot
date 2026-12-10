import { useState } from 'react';
import PanelGobernanzaTrl5 from '../componentes/PanelGobernanzaTrl5.jsx';
import { BarraProgreso } from '../componentes/ui/Cargador.jsx';
import { EsqueletoMonitor } from '../componentes/ui/Esqueletos.jsx';

/** Vista 2: Monitor de Gobernanza y KPIs TRL 5. */
export default function VistaGobernanzaTrl5({ flujo }) {
  // Por defecto la bitacora es global; el filtro por escenario activo es explicito.
  const [soloEscenarioActivo, setSoloEscenarioActivo] = useState(false);

  const recargar = (soloEscenario) =>
    flujo.cargarGobernanza({ soloEscenarioActivo: soloEscenario });
  const cambiarFiltro = (valor) => {
    setSoloEscenarioActivo(valor);
    recargar(valor);
  };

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
              escenarioActivo={flujo.escenarioActivo}
              soloEscenarioActivo={soloEscenarioActivo}
              alCambiarFiltro={cambiarFiltro}
              alActualizar={() => recargar(soloEscenarioActivo)}
            />
          </div>
        ) : (
          <EsqueletoMonitor />
        )}
      </main>
    </>
  );
}
