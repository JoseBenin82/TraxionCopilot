import { useState } from 'react';
import { createPortal } from 'react-dom';
import PanelChatCopiloto from './PanelChatCopiloto.jsx';
import Icono from './ui/Icono.jsx';

/**
 * Widget flotante del agente copiloto (esquina inferior derecha).
 * La ventana se oculta sin desmontarse para conservar la conversacion al colapsar.
 * Se monta en document.body porque las animaciones con transform de las vistas
 * convierten a su contenedor en la referencia de position: fixed.
 */
export default function WidgetChatCopiloto({ token, escenarioActivo }) {
  const [abierto, setAbierto] = useState(false);
  const alternar = () => setAbierto((actual) => !actual);

  return createPortal(
    <div className={`widget-chat ${abierto ? 'abierto' : ''}`}>
      <div
        id="ventana-agente-copiloto"
        className="widget-chat-ventana"
        role="dialog"
        aria-label="Agente copiloto"
        aria-hidden={!abierto}
        inert={!abierto}
      >
        <PanelChatCopiloto
          token={token}
          escenarioActivo={escenarioActivo}
          alColapsar={() => setAbierto(false)}
        />
      </div>

      <button
        type="button"
        className="widget-chat-boton"
        aria-expanded={abierto}
        aria-controls="ventana-agente-copiloto"
        aria-label={abierto ? 'Colapsar agente copiloto' : 'Abrir agente copiloto'}
        title={abierto ? 'Colapsar agente copiloto' : 'Abrir agente copiloto'}
        onClick={alternar}
      >
        <Icono nombre={abierto ? 'chevron-down' : 'robot'} tamano={abierto ? 26 : 30} />
      </button>
    </div>,
    document.body
  );
}
