import { Suspense, lazy, useState } from 'react';
import BarraEtapasFlujo from './componentes/BarraEtapasFlujo.jsx';
import EncabezadoOperativo from './componentes/EncabezadoOperativo.jsx';
import EtapaAprobacionHitl from './componentes/EtapaAprobacionHitl.jsx';
import EtapaAuditoriaAsIs from './componentes/EtapaAuditoriaAsIs.jsx';
import EtapaCopilotoReglas from './componentes/EtapaCopilotoReglas.jsx';
import EtapaDemandaArco from './componentes/EtapaDemandaArco.jsx';
import EtapaExportacionTaas from './componentes/EtapaExportacionTaas.jsx';
import EtapaOptimizacionVrp from './componentes/EtapaOptimizacionVrp.jsx';
import EtapaPlantillaEstandares from './componentes/EtapaPlantillaEstandares.jsx';
import PanelChatCopiloto from './componentes/PanelChatCopiloto.jsx';
import PanelGobernanzaTrl5 from './componentes/PanelGobernanzaTrl5.jsx';
import { useFlujoTraxCopilot } from './hooks/useFlujoTraxCopilot.js';
import { useSesionRbac } from './hooks/useSesionRbac.js';

const MapaRutasInteractivo = lazy(() => import('./componentes/MapaRutasInteractivo.jsx'));
const EtapaTableroImpacto = lazy(() => import('./componentes/EtapaTableroImpacto.jsx'));

function MensajesOperativos({ errorSesion, errorOperativo, notificacion, alLimpiar }) {
  return (
    <>
      {errorSesion && (
        <div className="banner-mensaje error" role="alert">
          <span>{errorSesion}</span>
        </div>
      )}
      {errorOperativo && (
        <div className="banner-mensaje error" role="alert">
          <span>{errorOperativo.mensaje}</span>
          <button type="button" className="boton boton-secundario" onClick={alLimpiar}>
            Cerrar
          </button>
        </div>
      )}
      {notificacion && (
        <div className="banner-mensaje exito" role="status">
          <span>{notificacion.mensaje}</span>
          <button type="button" className="boton boton-secundario" onClick={alLimpiar}>
            Cerrar
          </button>
        </div>
      )}
    </>
  );
}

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
      <Suspense fallback={<div className="tarjeta">Cargando tablero de impacto...</div>}>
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

function EspacioOperativoPrincipal({ flujo, rolSeleccionado, mostrandoGobernanza }) {
  if (mostrandoGobernanza) {
    return (
      <PanelGobernanzaTrl5
        kpisServicio={flujo.kpisServicio}
        bitacoraAuditoria={flujo.bitacoraAuditoria}
        estaCargando={flujo.estaCargando}
        alActualizar={flujo.cargarGobernanza}
      />
    );
  }
  if (flujo.etapaActiva <= 6) {
    return (
      <div className="rejilla-operativa">
        <ContenidoEtapaActiva flujo={flujo} rolActual={rolSeleccionado} />
        <Suspense fallback={<div className="tarjeta">Cargando mapa geoespacial...</div>}>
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
  return <ContenidoEtapaActiva flujo={flujo} rolActual={rolSeleccionado} />;
}

export default function Aplicacion() {
  const { sesion, saludSistema, rolSeleccionado, estaAutenticando, errorSesion, cambiarRol } =
    useSesionRbac();
  const flujo = useFlujoTraxCopilot(sesion ? sesion.token : '');
  const [mostrandoGobernanza, setMostrandoGobernanza] = useState(false);

  const manejarAlternarGobernanza = () => {
    const siguiente = !mostrandoGobernanza;
    setMostrandoGobernanza(siguiente);
    if (siguiente) {
      flujo.cargarGobernanza();
    }
  };

  const manejarCargarDemo = () => {
    setMostrandoGobernanza(false);
    flujo.cargarDemoPueblaCompleta();
  };

  return (
    <div className="contenedor-principal">
      <EncabezadoOperativo
        sesion={sesion}
        saludSistema={saludSistema}
        rolSeleccionado={rolSeleccionado}
        estaCargando={estaAutenticando || flujo.estaCargando}
        mostrandoGobernanza={mostrandoGobernanza}
        alCambiarRol={cambiarRol}
        alCargarDemoPuebla={manejarCargarDemo}
        alAlternarGobernanza={manejarAlternarGobernanza}
      />

      {!mostrandoGobernanza && (
        <BarraEtapasFlujo
          etapaActiva={flujo.etapaActiva}
          escenarioActivo={flujo.escenarioActivo}
          resultadoDemanda={flujo.resultadoDemanda}
          reglasIa={flujo.reglasIa}
          rutasOptimizadas={flujo.rutasOptimizadas}
          alSeleccionarEtapa={flujo.setEtapaActiva}
        />
      )}

      <main className="area-trabajo">
        <MensajesOperativos
          errorSesion={errorSesion}
          errorOperativo={flujo.errorOperativo}
          notificacion={flujo.notificacion}
          alLimpiar={flujo.limpiarMensajes}
        />
        <EspacioOperativoPrincipal
          flujo={flujo}
          rolSeleccionado={rolSeleccionado}
          mostrandoGobernanza={mostrandoGobernanza}
        />
        {!mostrandoGobernanza && (
          <PanelChatCopiloto token={sesion?.token} escenarioActivo={flujo.escenarioActivo} />
        )}
      </main>
    </div>
  );
}
