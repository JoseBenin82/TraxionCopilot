import { useEffect, useRef, useState } from 'react';
import { useChatCopiloto } from '../hooks/useChatCopiloto.js';
import { ACCIONES_AGENTE } from '../servicios/esquemasAgenteCopiloto.js';
import { CargadorPuntos } from './ui/Cargador.jsx';
import Icono from './ui/Icono.jsx';
import '../estilos/chatCopiloto.css';

const TEXTO_SEMAFORO = Object.freeze({
  VERDE: 'Verde: todas las reglas se cumplen',
  AMARILLO: 'Amarillo: reglas blandas requieren excepción del SUPERVISOR',
  ROJO: 'Rojo: hay una regla dura que bloquea la operación',
});

const MENSAJE_OPTIMIZAR = 'optimiza';
const MENSAJE_POR_QUE = '¿por qué esa ruta?';
const MENSAJE_IMPACTO = '¿cuánto ahorramos y cuáles son los KPIs?';

function SemaforoAgente({ semaforo }) {
  if (!semaforo) {
    return null;
  }
  return (
    <div className="semaforo-agente" role="status">
      <span className={`luz-semaforo ${semaforo.toLowerCase()}`} aria-hidden="true" />
      <span>{TEXTO_SEMAFORO[semaforo]}</span>
    </div>
  );
}

function ResumenCasoTraxion({ caso, alVolver }) {
  if (!caso) {
    return null;
  }
  const tiposUnidad = Object.entries(caso.units_by_type)
    .map(([tipo, cantidad]) => `${cantidad} ${tipo}`)
    .join(', ');
  return (
    <div className="item-tarjeta resumen-caso">
      <div className="cabecera-item">
        <strong>Caso Traxión · Chalco → Cuautitlán</strong>
        <SemaforoAgente semaforo={caso.traffic_light} />
      </div>
      <dl className="respuestas-jurado">
        <dt>Unidades</dt>
        <dd>
          {caso.units_total} ({tiposUnidad})
        </dd>
        <dt>Paradas</dt>
        <dd>{caso.stops_total}</dd>
        <dt>Tiempo máximo a bordo</dt>
        <dd>
          {caso.max_onboard_minutes ?? 'sin rutas'} min (límite: {caso.onboard_limit_minutes} min)
        </dd>
        <dt>Preguntas del agente</dt>
        <dd>
          <ol>
            {caso.agent_questions.map((pregunta) => (
              <li key={pregunta.question}>{pregunta.question}</li>
            ))}
          </ol>
        </dd>
      </dl>
      <p className="texto-resumen">{caso.summary}</p>
      <button type="button" className="boton boton-secundario" onClick={alVolver}>
        Volver al escenario activo
      </button>
    </div>
  );
}

function AvatarChat({ autor }) {
  const esAgente = autor !== 'planeador';
  return (
    <span
      className={`avatar-chat ${esAgente ? 'agente' : 'planeador'}`}
      title={esAgente ? 'Agente' : 'Tú'}
    >
      <Icono nombre={esAgente ? 'robot' : 'user'} tamano={esAgente ? 18 : 16} />
      <span className="texto-oculto">{esAgente ? 'Agente:' : 'Tú:'}</span>
    </span>
  );
}

function ListaMensajes({ mensajes, estaEscribiendo }) {
  const finalLista = useRef(null);

  useEffect(() => {
    finalLista.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [mensajes, estaEscribiendo]);

  return (
    <div className="lista-mensajes-chat" aria-live="polite">
      {mensajes.map((mensaje) => (
        <div key={mensaje.id} className={`fila-mensaje ${mensaje.autor}`}>
          <AvatarChat autor={mensaje.autor} />
          <p className={`burbuja-chat ${mensaje.autor}`}>{mensaje.texto}</p>
        </div>
      ))}
      {estaEscribiendo && (
        <div className="fila-mensaje agente">
          <AvatarChat autor="agente" />
          <p className="burbuja-chat agente indicador-escribiendo">
            <CargadorPuntos />
            <span className="texto-oculto">El agente está escribiendo</span>
          </p>
        </div>
      )}
      <div ref={finalLista} />
    </div>
  );
}

function BotonesRegistro({ pendiente, deshabilitado, alAccion, alPedirDireccion, opciones }) {
  const fila = pendiente.row;
  return (
    <>
      {opciones.includes(ACCIONES_AGENTE.darDireccion) && (
        <button
          type="button"
          className="boton boton-primario"
          disabled={deshabilitado}
          onClick={() => alPedirDireccion(fila)}
        >
          Dar dirección (fila {fila})
        </button>
      )}
      {opciones.includes(ACCIONES_AGENTE.usarColonia) && (
        <button
          type="button"
          className="boton boton-ambar"
          disabled={deshabilitado}
          onClick={() => alAccion(ACCIONES_AGENTE.usarColonia, fila)}
        >
          Usar colonia {pendiente.neighborhood_hint}
        </button>
      )}
      {opciones.includes(ACCIONES_AGENTE.excluir) && (
        <button
          type="button"
          className="boton boton-peligro"
          disabled={deshabilitado}
          onClick={() => alAccion(ACCIONES_AGENTE.excluir, fila)}
        >
          Excluir (fila {fila})
        </button>
      )}
    </>
  );
}

function BotonesOpciones({ respuesta, deshabilitado, alAccion, alMensaje, alPedirDireccion }) {
  const pendiente = respuesta.pending_items[0];
  return (
    <div className="grupo-botones opciones-agente">
      {respuesta.suggested_answers.map((sugerencia) => (
        <button
          key={sugerencia}
          type="button"
          className="chip"
          disabled={deshabilitado}
          onClick={() => alAccion(ACCIONES_AGENTE.responderDato, null, sugerencia)}
        >
          {sugerencia}
        </button>
      ))}
      {pendiente && (
        <BotonesRegistro
          pendiente={pendiente}
          opciones={respuesta.options}
          deshabilitado={deshabilitado}
          alAccion={alAccion}
          alPedirDireccion={alPedirDireccion}
        />
      )}
      {respuesta.ready_to_optimize && (
        <button
          type="button"
          className="boton boton-esmeralda"
          disabled={deshabilitado}
          onClick={() => alMensaje(MENSAJE_OPTIMIZAR)}
        >
          Optimizar rutas
        </button>
      )}
      {respuesta.traffic_light && (
        <>
          <button
            type="button"
            className="chip"
            disabled={deshabilitado}
            onClick={() => alMensaje(MENSAJE_POR_QUE)}
          >
            ¿Por qué esas rutas?
          </button>
          <button
            type="button"
            className="chip"
            disabled={deshabilitado}
            onClick={() => alMensaje(MENSAJE_IMPACTO)}
          >
            Costos y KPIs
          </button>
        </>
      )}
    </div>
  );
}

function ListaAlertasReglas({ alertas }) {
  if (alertas.length === 0) {
    return null;
  }
  return (
    <ul className="lista-alertas-reglas">
      {alertas.map((alerta) => (
        <li
          key={`${alerta.route_id}-${alerta.rule}`}
          className={`alerta-regla ${alerta.traffic_light.toLowerCase()}`}
        >
          <span
            className={`luz-semaforo ${alerta.traffic_light.toLowerCase()}`}
            aria-hidden="true"
          />
          <span>
            <strong>{alerta.rule_type === 'DURA' ? 'Regla dura' : 'Regla blanda'}:</strong>{' '}
            {alerta.message}
          </span>
        </li>
      ))}
    </ul>
  );
}

function EstadoRegistros({ respuesta }) {
  const filasExcluidas = respuesta.excluded_items.map((item) => item.row).join(', ');
  const filasAproximadas = respuesta.risk_flags.map((bandera) => bandera.row).join(', ');
  return (
    <div className="estado-registros">
      <span className="etiqueta-estado azul">{respuesta.agent_state}</span>
      <span>Pendientes: {respuesta.pending_items.length}</span>
      {filasExcluidas && <span>Excluidas para el coordinador: {filasExcluidas}</span>}
      {filasAproximadas && (
        <span className="etiqueta-estado ambar">Ubicación aproximada: {filasAproximadas}</span>
      )}
      <span className="texto-privacidad">
        LLM usado: {respuesta.llm_used ? 'sí' : 'no'} · Datos personales al LLM:{' '}
        {respuesta.pii_sent_to_llm ? 'sí' : 'no'}
        {respuesta.intent && ` · Intención: ${respuesta.intent}`}
        {respuesta.confidence != null && ` (${Math.round(respuesta.confidence * 100)}%)`}
      </span>
    </div>
  );
}

function FormularioChat({ filaDireccion, deshabilitado, alEnviar, alCancelarDireccion }) {
  const [texto, setTexto] = useState('');
  const etiqueta = filaDireccion
    ? `Dirección de la fila ${filaDireccion} (solo calle, número y colonia)`
    : 'Mensaje para el agente';

  const manejarEnviar = (evento) => {
    evento.preventDefault();
    if (!texto.trim()) {
      return;
    }
    alEnviar(texto.trim());
    setTexto('');
  };

  return (
    <form className="formulario-chat" onSubmit={manejarEnviar}>
      <label htmlFor="mensaje-agente" className="texto-oculto">
        {etiqueta}
      </label>
      <input
        id="mensaje-agente"
        type="text"
        maxLength={filaDireccion ? 300 : 500}
        value={texto}
        placeholder={etiqueta}
        autoComplete="off"
        onChange={(evento) => setTexto(evento.target.value)}
      />
      <button type="submit" className="boton boton-primario" disabled={deshabilitado}>
        <Icono nombre="send" />
        Enviar
      </button>
      {filaDireccion && (
        <button type="button" className="boton boton-secundario" onClick={alCancelarDireccion}>
          Cancelar
        </button>
      )}
    </form>
  );
}

function ConversacionAgente({ chat }) {
  const [filaDireccion, setFilaDireccion] = useState(null);
  const { respuesta, estaEscribiendo } = chat;

  const enviarTexto = (texto) => {
    if (filaDireccion) {
      chat.enviarAccion(ACCIONES_AGENTE.darDireccion, filaDireccion, texto);
      setFilaDireccion(null);
      return;
    }
    chat.enviarMensaje(texto);
  };

  return (
    <>
      <ListaMensajes mensajes={chat.mensajes} estaEscribiendo={estaEscribiendo} />
      {respuesta && (
        <>
          <SemaforoAgente semaforo={respuesta.traffic_light} />
          <ListaAlertasReglas alertas={respuesta.rule_alerts} />
          <BotonesOpciones
            respuesta={respuesta}
            deshabilitado={estaEscribiendo}
            alAccion={chat.enviarAccion}
            alMensaje={chat.enviarMensaje}
            alPedirDireccion={setFilaDireccion}
          />
          <EstadoRegistros respuesta={respuesta} />
        </>
      )}
      <FormularioChat
        filaDireccion={filaDireccion}
        deshabilitado={estaEscribiendo}
        alEnviar={enviarTexto}
        alCancelarDireccion={() => setFilaDireccion(null)}
      />
    </>
  );
}

export default function PanelChatCopiloto({ token, escenarioActivo, alColapsar }) {
  const chat = useChatCopiloto(token, escenarioActivo?.scenario_id);

  return (
    <section className="tarjeta panel-chat-copiloto">
      <div className="cabecera-item cabecera-chat">
        <h2>
          <span className="avatar-chat agente">
            <Icono nombre="robot" tamano={18} />
          </span>
          Agente copiloto
        </h2>
        <div className="acciones-cabecera-chat">
          <button
            type="button"
            className="boton boton-secundario"
            disabled={!token || chat.estaEscribiendo}
            onClick={chat.ejecutarCasoTraxion}
          >
            Caso Traxión
          </button>
          {alColapsar && (
            <button
              type="button"
              className="boton-icono"
              onClick={alColapsar}
              aria-label="Colapsar agente copiloto"
              title="Colapsar"
            >
              <Icono nombre="minus" />
            </button>
          )}
        </div>
      </div>
      <p className="subtitulo-seccion">
        El código decide y el agente solo conversa: pregunta lo que falta, nunca inventa ubicaciones
        y no envía datos personales al LLM.
      </p>

      {chat.errorChat && (
        <div className="banner-mensaje error" role="alert">
          <span>{chat.errorChat}</span>
          <button type="button" className="boton boton-secundario" onClick={chat.limpiarError}>
            Cerrar
          </button>
        </div>
      )}

      <ResumenCasoTraxion caso={chat.casoTraxion} alVolver={chat.volverAlEscenarioActivo} />

      {chat.escenarioId ? (
        <ConversacionAgente key={chat.escenarioId} chat={chat} />
      ) : (
        <p className="subtitulo-seccion">
          Selecciona un escenario o ejecuta el Caso Traxión para conversar con el agente.
        </p>
      )}
    </section>
  );
}
