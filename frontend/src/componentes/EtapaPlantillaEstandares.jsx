import { useState } from 'react';

const ROLES_SUPERVISOR = new Set(['SUPERVISOR', 'ADMIN_TAAS']);

function ListaExcepcionesPlantilla({
  excepciones,
  puedeAutorizarSupervisor,
  estaCargando,
  justificacion,
  alResolverExcepcion,
}) {
  if (!excepciones.length) {
    return null;
  }
  return (
    <div className="lista-elementos">
      <h3>Excepciones en Ambar (Autorizacion Supervisor)</h3>
      {excepciones.map((exc) => (
        <div key={exc.exception_id} className="item-tarjeta ambar">
          <div className="cabecera-item">
            <strong>
              {exc.parameter_name}: solicitado {exc.requested_value} (umbral{' '}
              {exc.corporate_threshold})
            </strong>
            <span className="etiqueta-estado ambar">{exc.status}</span>
          </div>
          {exc.status === 'PENDIENTE_SUPERVISOR' && (
            <div className="grupo-botones">
              <button
                type="button"
                className="boton boton-esmeralda"
                disabled={estaCargando || !puedeAutorizarSupervisor}
                onClick={() =>
                  alResolverExcepcion(
                    exc.exception_id,
                    true,
                    justificacion || 'Autorizado por Supervisor de Operaciones'
                  )
                }
              >
                Autorizar Excepcion (Supervisor)
              </button>
              {!puedeAutorizarSupervisor && (
                <span className="subtitulo-seccion">
                  Cambia al rol Supervisor de Operaciones en la barra superior para autorizar.
                </span>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

export default function EtapaPlantillaEstandares({
  escenarioActivo,
  plantillas,
  asignacionPlantilla,
  rolActual,
  estaCargando,
  alAsignarPlantilla,
  alResolverExcepcion,
  alContinuar,
}) {
  const [plantillaId, setPlantillaId] = useState(escenarioActivo?.template_id || 'TPL-IND-01');
  const [radioCaminata, setRadioCaminata] = useState(600);
  const [tiempoAbordo, setTiempoAbordo] = useState(60);
  const [ocupacionObjetivo, setOcupacionObjetivo] = useState(85);
  const [holguraLlegada, setHolguraLlegada] = useState(15);
  const [justificacion, setJustificacion] = useState('');

  const plantillaSeleccionada =
    plantillas.find((item) => item.template_id === plantillaId) || plantillas[0];

  const manejarSeleccionPlantilla = (idNuevo) => {
    setPlantillaId(idNuevo);
    const encontrada = plantillas.find((item) => item.template_id === idNuevo);
    if (!encontrada) {
      return;
    }
    setRadioCaminata(encontrada.soft_rules.max_walking_radius_meters);
    setTiempoAbordo(encontrada.soft_rules.max_onboard_minutes);
    setOcupacionObjetivo(encontrada.soft_rules.target_occupancy_pct);
    setHolguraLlegada(encontrada.soft_rules.arrival_buffer_minutes);
  };

  const manejarAplicar = async (evento) => {
    evento.preventDefault();
    if (!plantillaSeleccionada) {
      return;
    }
    await alAsignarPlantilla(
      plantillaSeleccionada.template_id,
      {
        max_walking_radius_meters: Number(radioCaminata),
        max_onboard_minutes: Number(tiempoAbordo),
        target_occupancy_pct: Number(ocupacionObjetivo),
        min_occupancy_without_justification_pct:
          plantillaSeleccionada.soft_rules.min_occupancy_without_justification_pct,
        arrival_buffer_minutes: Number(holguraLlegada),
        ev_candidate_max_daily_km: plantillaSeleccionada.soft_rules.ev_candidate_max_daily_km,
      },
      justificacion
    );
  };

  return (
    <section className="tarjeta">
      <h2>Etapa 2 — Plantilla de Estandares (CU-02 y Modo Social CU-09)</h2>
      <p className="subtitulo-seccion">
        Las Reglas Duras (NOM-087, 0% sobrecupo, ISO 39001) permanecen bloqueadas. Selecciona
        Movilidad con Causa para activar optimizacion social de beneficiarios.
      </p>

      {!escenarioActivo ? (
        <p className="subtitulo-seccion">Primero crea o selecciona un escenario en la Etapa 1.</p>
      ) : (
        <form onSubmit={manejarAplicar}>
          <div className="campo-formulario">
            <label htmlFor="selector-plantilla">Perfil corporativo oficial</label>
            <select
              id="selector-plantilla"
              value={plantillaId}
              onChange={(evento) => manejarSeleccionPlantilla(evento.target.value)}
            >
              {plantillas.map((item) => (
                <option key={item.template_id} value={item.template_id}>
                  {item.name} ({item.objective_mode}) — v{item.version}
                </option>
              ))}
            </select>
          </div>

          {plantillaSeleccionada && (
            <div className="item-tarjeta" style={{ marginTop: '10px' }}>
              <strong>Reglas Duras (Bloqueadas):</strong> 0% sobrecupo · NOM-087 max{' '}
              {plantillaSeleccionada.hard_rules.max_continuous_driving_minutes} min continuos /{' '}
              {plantillaSeleccionada.hard_rules.mandatory_rest_minutes} min descanso · LFT ·{' '}
              {plantillaSeleccionada.hard_rules.restricted_zone_ids.length} poligonos ISO 39001.
            </div>
          )}

          <h3>Reglas Blandas Parametrizables</h3>
          <div className="rejilla-formulario">
            <div className="campo-formulario">
              <label htmlFor="campo-radio">Radio caminata max (m)</label>
              <input
                id="campo-radio"
                type="number"
                min={100}
                max={1500}
                value={radioCaminata}
                onChange={(evento) => setRadioCaminata(evento.target.value)}
              />
            </div>
            <div className="campo-formulario">
              <label htmlFor="campo-bordo">Tiempo max a bordo (min)</label>
              <input
                id="campo-bordo"
                type="number"
                min={15}
                max={120}
                value={tiempoAbordo}
                onChange={(evento) => setTiempoAbordo(evento.target.value)}
              />
            </div>
            <div className="campo-formulario">
              <label htmlFor="campo-ocupacion">Ocupacion objetivo (%)</label>
              <input
                id="campo-ocupacion"
                type="number"
                min={50}
                max={100}
                value={ocupacionObjetivo}
                onChange={(evento) => setOcupacionObjetivo(evento.target.value)}
              />
            </div>
            <div className="campo-formulario">
              <label htmlFor="campo-holgura">Holgura llegada (min)</label>
              <input
                id="campo-holgura"
                type="number"
                min={5}
                max={60}
                value={holguraLlegada}
                onChange={(evento) => setHolguraLlegada(evento.target.value)}
              />
            </div>
          </div>

          <div className="campo-formulario">
            <label htmlFor="campo-justificacion">
              Justificacion (requerida si flexibilizas fuera del umbral corporativo)
            </label>
            <input
              id="campo-justificacion"
              placeholder="Ej. Acuerdo temporal de arranque en turno nocturno"
              value={justificacion}
              onChange={(evento) => setJustificacion(evento.target.value)}
            />
          </div>

          <div className="grupo-botones">
            <button type="submit" className="boton boton-primario" disabled={estaCargando}>
              Aplicar Plantilla al Escenario
            </button>
            <button type="button" className="boton boton-secundario" onClick={alContinuar}>
              Continuar a Auditoria As-Is (Etapa 3)
            </button>
          </div>
        </form>
      )}

      <ListaExcepcionesPlantilla
        excepciones={asignacionPlantilla?.exceptions || []}
        puedeAutorizarSupervisor={ROLES_SUPERVISOR.has(rolActual)}
        estaCargando={estaCargando}
        justificacion={justificacion}
        alResolverExcepcion={alResolverExcepcion}
      />
    </section>
  );
}
