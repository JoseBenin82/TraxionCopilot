import { useState } from 'react';
import { ESCENARIO_DEMO_PUEBLA } from '../constantes/catalogos.js';

function SelectorEscenario({ escenarios, escenarioActivo, alSeleccionarEscenario }) {
  if (escenarios.length === 0) {
    return null;
  }
  return (
    <div className="campo-formulario">
      <label htmlFor="selector-escenario-existente">Escenario existente</label>
      <select
        id="selector-escenario-existente"
        value={escenarioActivo?.scenario_id || ''}
        onChange={(evento) => {
          if (evento.target.value) {
            alSeleccionarEscenario(evento.target.value);
          }
        }}
      >
        <option value="">Selecciona un escenario guardado...</option>
        {escenarios.map((item) => (
          <option key={item.scenario_id} value={item.scenario_id}>
            {item.name} ({item.region}) — {item.status}
          </option>
        ))}
      </select>
    </div>
  );
}

function FormularioNuevoEscenario({ estaCargando, alCrearEscenario }) {
  const [nombre, setNombre] = useState(ESCENARIO_DEMO_PUEBLA.name);
  const [cliente, setCliente] = useState(ESCENARIO_DEMO_PUEBLA.client_name);
  const [region, setRegion] = useState(ESCENARIO_DEMO_PUEBLA.region);
  const [destino, setDestino] = useState(ESCENARIO_DEMO_PUEBLA.destination_name);

  const manejarCrearEscenario = async (evento) => {
    evento.preventDefault();
    await alCrearEscenario({
      ...ESCENARIO_DEMO_PUEBLA,
      name: nombre,
      client_name: cliente,
      region,
      destination_name: destino,
    });
  };

  return (
    <>
      <h3>Crear Nuevo Escenario</h3>
      <form onSubmit={manejarCrearEscenario}>
        <div className="rejilla-formulario">
          <div className="campo-formulario">
            <label htmlFor="campo-nombre-escenario">Nombre del escenario</label>
            <input
              id="campo-nombre-escenario"
              value={nombre}
              onChange={(evento) => setNombre(evento.target.value)}
              required
            />
          </div>
          <div className="campo-formulario">
            <label htmlFor="campo-cliente">Cliente / Planta</label>
            <input
              id="campo-cliente"
              value={cliente}
              onChange={(evento) => setCliente(evento.target.value)}
              required
            />
          </div>
          <div className="campo-formulario">
            <label htmlFor="campo-region">Region operativa</label>
            <input
              id="campo-region"
              value={region}
              onChange={(evento) => setRegion(evento.target.value)}
              required
            />
          </div>
          <div className="campo-formulario">
            <label htmlFor="campo-destino">Sede destino</label>
            <input
              id="campo-destino"
              value={destino}
              onChange={(evento) => setDestino(evento.target.value)}
              required
            />
          </div>
        </div>
        <button type="submit" className="boton boton-primario" disabled={estaCargando}>
          Crear Escenario con Patios y 3 Turnos
        </button>
      </form>
    </>
  );
}

function FormularioCargaDemanda({
  escenarioActivo,
  estaCargando,
  alCargarDemanda,
  alContinuar,
  textoContinuar,
}) {
  const [archivoSeleccionado, setArchivoSeleccionado] = useState(null);
  const [proyectarNodoVial, setProyectarNodoVial] = useState(true);

  const manejarSubirArchivo = async (evento) => {
    evento.preventDefault();
    if (!archivoSeleccionado) {
      return;
    }
    await alCargarDemanda(archivoSeleccionado, proyectarNodoVial);
  };

  return (
    <>
      <h3>Cargar Padron de Pasajeros (CSV o Excel .xlsx)</h3>
      <form onSubmit={manejarSubirArchivo}>
        <div className="campo-formulario">
          <label htmlFor="archivo-demanda-csv">Archivo CSV / XLSX</label>
          <input
            id="archivo-demanda-csv"
            type="file"
            accept=".csv,.xlsx"
            onChange={(evento) => setArchivoSeleccionado(evento.target.files?.[0] || null)}
          />
        </div>
        <label style={{ display: 'flex', gap: '8px', marginTop: '8px', fontSize: '0.84rem' }}>
          <input
            type="checkbox"
            checked={proyectarNodoVial}
            onChange={(evento) => setProyectarNodoVial(evento.target.checked)}
          />
          Proyectar coordenadas al nodo vial mas cercano (privacidad geoespacial)
        </label>
        <div className="grupo-botones">
          <button
            type="submit"
            className="boton boton-esmeralda"
            disabled={estaCargando || !archivoSeleccionado}
          >
            Procesar y Anonimizar Padron
          </button>
          <button
            type="button"
            className="boton boton-secundario"
            onClick={alContinuar}
            disabled={escenarioActivo.total_passengers === 0}
          >
            {textoContinuar}
          </button>
        </div>
      </form>
    </>
  );
}

function SeccionConsulta({ hayEscenarios, escenarioActivo, alContinuar, textoContinuar }) {
  return (
    <>
      {!hayEscenarios && (
        <p className="subtitulo-seccion">
          Aun no hay escenarios guardados. Un Planeador debe crear y aprobar uno primero.
        </p>
      )}
      {escenarioActivo && alContinuar && (
        <div className="grupo-botones">
          <button type="button" className="boton boton-esmeralda" onClick={alContinuar}>
            {textoContinuar}
          </button>
        </div>
      )}
    </>
  );
}

function ResumenDemanda({ resultadoDemanda, estaCargando, alDescargarErrores }) {
  return (
    <div className="lista-elementos">
      <div className="rejilla-metricas">
        <div className="caja-metrica">
          <span className="etiqueta">Filas recibidas</span>
          <span className="valor">{resultadoDemanda.total_rows_received}</span>
        </div>
        <div className="caja-metrica">
          <span className="etiqueta">Pasajeros anonimizados</span>
          <span className="valor">{resultadoDemanda.valid_passengers_ingested}</span>
        </div>
        <div className="caja-metrica">
          <span className="etiqueta">Filas invalidas aisladas</span>
          <span className="valor">{resultadoDemanda.invalid_rows_isolated}</span>
        </div>
      </div>
      <div className="item-tarjeta">
        <strong>Columnas PII eliminadas (ARCO):</strong>{' '}
        {resultadoDemanda.pii_columns_dropped.length > 0
          ? resultadoDemanda.pii_columns_dropped.join(', ')
          : 'Sin columnas PII detectadas'}
      </div>
      {resultadoDemanda.invalid_rows_isolated > 0 && (
        <button
          type="button"
          className="boton boton-ambar"
          onClick={alDescargarErrores}
          disabled={estaCargando}
        >
          Descargar Reporte CSV de Filas Invalidas (Excepcion E1)
        </button>
      )}
    </div>
  );
}

const TEXTO_GATE_1 =
  'Gate 1 (ARCO / ISO 27001): descarta automaticamente columnas PII (nombre, telefono, CURP), genera token_pasajero y proyecta al nodo vial mas cercano.';
const TEXTO_SELECCION =
  'Selecciona el escenario sobre el que quieres trabajar. La demanda ya fue anonimizada (Gate 1).';

export default function EtapaDemandaArco({
  escenarios,
  escenarioActivo,
  resultadoDemanda,
  estaCargando,
  alSeleccionarEscenario,
  alCrearEscenario,
  alCargarDemanda,
  alDescargarErrores,
  alContinuar,
  soloLectura = false,
  textoContinuar = 'Continuar a Plantilla (Etapa 2)',
}) {
  return (
    <section className="tarjeta">
      <h2>{soloLectura ? 'Escenarios disponibles' : 'Ingesta y anonimización de demanda'}</h2>
      <p className="subtitulo-seccion">{soloLectura ? TEXTO_SELECCION : TEXTO_GATE_1}</p>

      <SelectorEscenario
        escenarios={escenarios}
        escenarioActivo={escenarioActivo}
        alSeleccionarEscenario={alSeleccionarEscenario}
      />

      {soloLectura ? (
        <SeccionConsulta
          hayEscenarios={escenarios.length > 0}
          escenarioActivo={escenarioActivo}
          alContinuar={alContinuar}
          textoContinuar={textoContinuar}
        />
      ) : (
        <>
          <FormularioNuevoEscenario
            estaCargando={estaCargando}
            alCrearEscenario={alCrearEscenario}
          />
          {escenarioActivo && (
            <FormularioCargaDemanda
              escenarioActivo={escenarioActivo}
              estaCargando={estaCargando}
              alCargarDemanda={alCargarDemanda}
              alContinuar={alContinuar}
              textoContinuar={textoContinuar}
            />
          )}
        </>
      )}

      {resultadoDemanda && (
        <ResumenDemanda
          resultadoDemanda={resultadoDemanda}
          estaCargando={estaCargando}
          alDescargarErrores={alDescargarErrores}
        />
      )}
    </section>
  );
}
