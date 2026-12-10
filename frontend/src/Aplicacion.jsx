import { useEffect, useState } from 'react';
import EncabezadoOperativo from './componentes/EncabezadoOperativo.jsx';
import Icono from './componentes/ui/Icono.jsx';
import TabTemplate from './componentes/tabs/TabTemplate.jsx';
import { crearTabStore, useTabStore } from './componentes/tabs/TabStore.js';
import { leerTabDeHash, sincronizarTabConHash } from './componentes/tabs/sincronizarHash.js';
import { etapaPermitida, obtenerPermisosRol, primeraEtapaRol } from './constantes/permisosRol.js';
import { useFlujoTraxCopilot } from './hooks/useFlujoTraxCopilot.js';
import { useSesionRbac } from './hooks/useSesionRbac.js';
import VistaGobernanzaTrl5 from './vistas/VistaGobernanzaTrl5.jsx';
import VistaTraxCopilot from './vistas/VistaTraxCopilot.jsx';

const TAB_TRAX_ROUTER = 'trax-router';
const TAB_MONITOR = 'monitor';
const IDS_TABS = [TAB_TRAX_ROUTER, TAB_MONITOR];

function MensajesOperativos({ errorSesion, errorOperativo, notificacion, alLimpiar }) {
  return (
    <>
      {errorSesion && (
        <div className="banner-mensaje error" role="alert">
          <Icono nombre="alert-triangle" tamano={18} />
          <span>{errorSesion}</span>
        </div>
      )}
      {errorOperativo && (
        <div className="banner-mensaje error" role="alert">
          <Icono nombre="alert-triangle" tamano={18} />
          <span>{errorOperativo.mensaje}</span>
          <button
            type="button"
            className="boton-icono"
            onClick={alLimpiar}
            aria-label="Cerrar mensaje"
          >
            <Icono nombre="x" />
          </button>
        </div>
      )}
      {notificacion && (
        <div className="banner-mensaje exito" role="status">
          <Icono nombre="check-circle" tamano={18} />
          <span>{notificacion.mensaje}</span>
          <button
            type="button"
            className="boton-icono"
            onClick={alLimpiar}
            aria-label="Cerrar mensaje"
          >
            <Icono nombre="x" />
          </button>
        </div>
      )}
    </>
  );
}

export default function Aplicacion() {
  const { sesion, saludSistema, rolSeleccionado, estaAutenticando, errorSesion, cambiarRol } =
    useSesionRbac();
  const flujo = useFlujoTraxCopilot(sesion ? sesion.token : '');
  const [tabStore] = useState(() => crearTabStore(leerTabDeHash(IDS_TABS) ?? TAB_TRAX_ROUTER));

  useEffect(() => sincronizarTabConHash(tabStore, IDS_TABS), [tabStore]);

  // Carga el monitor al entrar a la pestana, incluso si se restaura desde la URL tras un refresh.
  const idTabActiva = useTabStore(tabStore, (estado) => estado.idActiva);
  const { cargarGobernanza } = flujo;
  const hayToken = Boolean(sesion);
  const permisos = obtenerPermisosRol(rolSeleccionado);
  const { etapaActiva, setEtapaActiva } = flujo;

  // Al cambiar de rol se sale de las vistas que el rol nuevo no puede ver.
  useEffect(() => {
    if (!permisos.verMonitor && idTabActiva === TAB_MONITOR) {
      tabStore.getState().seleccionar(TAB_TRAX_ROUTER);
    }
  }, [permisos.verMonitor, idTabActiva, tabStore]);

  useEffect(() => {
    if (!etapaPermitida(rolSeleccionado, etapaActiva)) {
      setEtapaActiva(primeraEtapaRol(rolSeleccionado));
    }
  }, [rolSeleccionado, etapaActiva, setEtapaActiva]);

  useEffect(() => {
    if (idTabActiva === TAB_MONITOR && hayToken && permisos.verMonitor) {
      cargarGobernanza();
    }
  }, [idTabActiva, hayToken, permisos.verMonitor, cargarGobernanza]);

  const tabsDisponibles = [
    {
      id: TAB_TRAX_ROUTER,
      etiqueta: 'Trax Router',
      icono: 'compass',
      render: () => (
        <VistaTraxCopilot flujo={flujo} rolSeleccionado={rolSeleccionado} token={sesion?.token} />
      ),
    },
    {
      id: TAB_MONITOR,
      etiqueta: 'Monitor',
      icono: 'activity',
      render: () => <VistaGobernanzaTrl5 flujo={flujo} />,
    },
  ];
  const tabs = tabsDisponibles.filter((tab) => tab.id !== TAB_MONITOR || permisos.verMonitor);

  const [cargandoDemo, setCargandoDemo] = useState(false);
  const manejarCargarDemo = async () => {
    tabStore.getState().seleccionar(TAB_TRAX_ROUTER);
    setCargandoDemo(true);
    try {
      await flujo.cargarDemoPueblaCompleta();
    } finally {
      setCargandoDemo(false);
    }
  };

  return (
    <div className="contenedor-principal">
      <EncabezadoOperativo
        sesion={sesion}
        saludSistema={saludSistema}
        rolSeleccionado={rolSeleccionado}
        estaCargando={estaAutenticando || flujo.estaCargando}
        cargandoDemo={cargandoDemo}
        alCambiarRol={cambiarRol}
        alCargarDemoPuebla={manejarCargarDemo}
        puedeCargarDemo={permisos.puedeEditar}
      />

      <div className="franja-mensajes">
        <MensajesOperativos
          errorSesion={errorSesion}
          errorOperativo={flujo.errorOperativo}
          notificacion={flujo.notificacion}
          alLimpiar={flujo.limpiarMensajes}
        />
      </div>

      <TabTemplate tabs={tabs} store={tabStore} etiqueta="Vistas del dashboard" />
    </div>
  );
}
