import { Suspense, lazy } from 'react';
import { calcularEtapasCompletadas } from '../utilidades/etapasCompletadas.js';
import BarraEtapasFlujo from '../componentes/BarraEtapasFlujo.jsx';
import EtapaAprobacionHitl from '../componentes/EtapaAprobacionHitl.jsx';
import EtapaAuditoriaAsIs from '../componentes/EtapaAuditoriaAsIs.jsx';
import EtapaCopilotoReglas from '../componentes/EtapaCopilotoReglas.jsx';
import EtapaDemandaArco from '../componentes/EtapaDemandaArco.jsx';
import EtapaExportacionTaas from '../componentes/EtapaExportacionTaas.jsx';
import EtapaOptimizacionVrp from '../componentes/EtapaOptimizacionVrp.jsx';
import EtapaPlantillaEstandares from '../componentes/EtapaPlantillaEstandares.jsx';
import WidgetChatCopiloto from '../componentes/WidgetChatCopiloto.jsx';
import { BarraProgreso } from '../componentes/ui/Cargador.jsx';
import { EsqueletoMapa, EsqueletoTablero } from '../componentes/ui/Esqueletos.jsx';

const MapaRutasInteractivo = lazy(() => import('../componentes/MapaRutasInteractivo.jsx'));
const EtapaTableroImpacto = lazy(() => import('../componentes/EtapaTableroImpacto.jsx'));

function ContenidoEtapaActiva({ flujo, rolActual }) {
  const etapa = flujo.etapaActiva;
  if (etapa === 1) {
    return (
      <EtapaDemandaArco
        escenarios={flujo.escenarios}
        escenarioActivo={flujo.escenarioActivo}
        resultadoDemanda={flujo.resultadoDemanda}
        estaCargando={flujo.estaCargando}
        alSeleccionarEscenario={flujo.seleccionarEscenario}
        alCrearEscenario={flujo.crearEscenario}
        alCargarDemanda={flujo.cargarDemanda}
        alDescargarErrores={flujo.descargarErroresCsv}
        alContinuar={() => flujo.setEtapaActiva(2)}
      />
    );
  }
  if (etapa === 2) {
    return (
      <EtapaPlantillaEstandares
        escenarioActivo={flujo.escenarioActivo}
        plantillas={flujo.plantillas}
        asignacionPlantilla={flujo.asignacionPlantilla}
        rolActual={rolActual}
        estaCargando={flujo.estaCargando}
        alAsignarPlantilla={flujo.asignarPlantilla}
        alResolverExcepcion={flujo.resolverExcepcionPlantilla}
        alContinuar={() => flujo.setEtapaActiva(3)}
      />
    );
  }
  if (etapa === 3) {
    return (
      <EtapaAuditoriaAsIs
        escenarioActivo={flujo.escenarioActivo}
        auditoriaAsIs={flujo.auditoriaAsIs}
        estaCargando={flujo.estaCargando}
        alEjecutarAuditoria={flujo.ejecutarAuditoriaAsIs}
        alContinuar={() => flujo.setEtapaActiva(4)}
      />
    );
  }
  if (etapa === 4) {
    return (
      <EtapaCopilotoReglas
        escenarioActivo={flujo.escenarioActivo}
        reglasIa={flujo.reglasIa}
        ultimaRespuestaParseo={flujo.ultimaRespuestaParseo}
        estaCargando={flujo.estaCargando}
        alEnviarInstruccion={flujo.enviarReglaCopiloto}
        alConfirmarRegla={flujo.confirmarReglaIa}
        alContinuar={() => flujo.setEtapaActiva(5)}
      />
    );
  }
  if (etapa === 5) {
    return (
      <EtapaOptimizacionVrp
        escenarioActivo={flujo.escenarioActivo}
        plantillas={flujo.plantillas}
        resultadoOptimizacion={flujo.resultadoOptimizacion}
        rutasOptimizadas={flujo.rutasOptimizadas}
        estaCargando={flujo.estaCargando}
        alOptimizar={flujo.ejecutarOptimizacionVrp}
        alContinuar={() => flujo.setEtapaActiva(6)}
      />
    );
  }
  if (etapa === 6) {
    return (
      <EtapaAprobacionHitl
        escenarioActivo={flujo.escenarioActivo}
        rutasOptimizadas={flujo.rutasOptimizadas}
        explicacionRutas={flujo.explicacionRutas}
        advertenciasAjuste={flujo.advertenciasAjuste}
        estaCargando={flujo.estaCargando}
        alDecidirRuta={flujo.decidirSobreRuta}
        alAprobarEscenario={flujo.aprobarEscenarioCompleto}
        alContinuar={() => {
          flujo.cargarTableroImpacto();
          flujo.setEtapaActiva(7);
        }}
      />
    );
  }
  if (etapa === 7) {
    return (
      <Suspense fallback={<EsqueletoTablero />}>
        <EtapaTableroImpacto
          tableroImpacto={flujo.tableroImpacto}
          estaCargando={flujo.estaCargando}
          alRecargarTablero={flujo.cargarTableroImpacto}
          alDescargarReporte={(formato) => flujo.descargarArtefacto('reporte_impacto', formato)}
          alContinuar={() => flujo.setEtapaActiva(8)}
        />
      </Suspense>
    );
  }
  return (
    <EtapaExportacionTaas
      escenarioActivo={flujo.escenarioActivo}
      rolActual={rolActual}
      resultadoPublicacion={flujo.resultadoPublicacion}
      estaCargando={flujo.estaCargando}
      alDescargarArtefacto={flujo.descargarArtefacto}
      alPublicarTaas={flujo.publicarEnEcosistemaTaas}
    />
  );
}

function EspacioOperativoPrincipal({ flujo, rolSeleccionado }) {
  if (flujo.etapaActiva <= 6) {
    return (
      <div
        className={`rejilla-operativa ${flujo.etapaActiva === 3 && flujo.auditoriaAsIs ? 'altura-del-mapa' : ''}`}
      >
        <div key={flujo.etapaActiva} className="transicion-entrada">
          <ContenidoEtapaActiva flujo={flujo} rolActual={rolSeleccionado} />
        </div>
        <Suspense fallback={<EsqueletoMapa />}>
          <MapaRutasInteractivo
            escenarioActivo={flujo.escenarioActivo}
            resultadoDemanda={flujo.resultadoDemanda}
            auditoriaAsIs={flujo.auditoriaAsIs}
            rutasOptimizadas={flujo.rutasOptimizadas}
            permitirArrastreParadas={flujo.etapaActiva === 6}
            alMoverParada={flujo.moverParadaEnMapa}
          />
        </Suspense>
      </div>
    );
  }
  return (
    <div key={flujo.etapaActiva} className="transicion-entrada">
      <ContenidoEtapaActiva flujo={flujo} rolActual={rolSeleccionado} />
    </div>
  );
}

/** Vista 1 (Trax Router): flujo operativo TraxCopilot, etapas 1 a 8. */
export default function VistaTraxCopilot({ flujo, rolSeleccionado, token }) {
  return (
    <>
      <BarraEtapasFlujo
        etapaActiva={flujo.etapaActiva}
        escenarioActivo={flujo.escenarioActivo}
        resultadoDemanda={flujo.resultadoDemanda}
        reglasIa={flujo.reglasIa}
        rutasOptimizadas={flujo.rutasOptimizadas}
        etapasCompletadas={calcularEtapasCompletadas(flujo)}
        alSeleccionarEtapa={flujo.setEtapaActiva}
      />
      <BarraProgreso activa={flujo.estaCargando} />
      <main className="area-trabajo" aria-busy={flujo.estaCargando}>
        <EspacioOperativoPrincipal flujo={flujo} rolSeleccionado={rolSeleccionado} />
      </main>
      <WidgetChatCopiloto token={token} escenarioActivo={flujo.escenarioActivo} />
    </>
  );
}
