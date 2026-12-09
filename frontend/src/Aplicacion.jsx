import { useState } from 'react';
import EncabezadoOperativo from './componentes/EncabezadoOperativo.jsx';
import TabTemplate from './componentes/tabs/TabTemplate.jsx';
import { crearTabStore } from './componentes/tabs/TabStore.js';
import { useFlujoTraxCopilot } from './hooks/useFlujoTraxCopilot.js';
import { useSesionRbac } from './hooks/useSesionRbac.js';
import VistaGobernanzaTrl5 from './vistas/VistaGobernanzaTrl5.jsx';
import VistaTraxCopilot from './vistas/VistaTraxCopilot.jsx';

const TAB_ANALIZADOR = 'analizador-rutas';
const TAB_MONITOR = 'monitor';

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

export default function Aplicacion() {
  const { sesion, saludSistema, rolSeleccionado, estaAutenticando, errorSesion, cambiarRol } =
    useSesionRbac();
  const flujo = useFlujoTraxCopilot(sesion ? sesion.token : '');
  const [tabStore] = useState(() => crearTabStore(TAB_ANALIZADOR));

  const tabs = [
    {
      id: TAB_ANALIZADOR,
      etiqueta: 'Analizador de rutas',
      render: () => <VistaTraxCopilot flujo={flujo} rolSeleccionado={rolSeleccionado} />,
    },
    {
      id: TAB_MONITOR,
      etiqueta: 'Monitor',
      render: () => <VistaGobernanzaTrl5 flujo={flujo} />,
    },
  ];

  const manejarActivacionTab = (id) => {
    if (id === TAB_MONITOR) {
      flujo.cargarGobernanza();
    }
  };

  const manejarCargarDemo = () => {
    tabStore.getState().seleccionar(TAB_ANALIZADOR);
    flujo.cargarDemoPueblaCompleta();
  };

  return (
    <div className="contenedor-principal">
      <EncabezadoOperativo
        sesion={sesion}
        saludSistema={saludSistema}
        rolSeleccionado={rolSeleccionado}
        estaCargando={estaAutenticando || flujo.estaCargando}
        alCambiarRol={cambiarRol}
        alCargarDemoPuebla={manejarCargarDemo}
      />

      <div className="franja-mensajes">
        <MensajesOperativos
          errorSesion={errorSesion}
          errorOperativo={flujo.errorOperativo}
          notificacion={flujo.notificacion}
          alLimpiar={flujo.limpiarMensajes}
        />
      </div>

      <TabTemplate
        tabs={tabs}
        store={tabStore}
        etiqueta="Vistas del dashboard"
        alActivarTab={manejarActivacionTab}
      />
    </div>
  );
}
