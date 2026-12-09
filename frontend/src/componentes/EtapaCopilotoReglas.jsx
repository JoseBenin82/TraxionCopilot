import { useState } from 'react';
import { EJEMPLOS_COPILOTO } from '../constantes/catalogos.js';

export default function EtapaCopilotoReglas({
  escenarioActivo,
  reglasIa,
  ultimaRespuestaParseo,
  estaCargando,
  alEnviarInstruccion,
  alConfirmarRegla,
  alContinuar,
}) {
  const [instruccion, setInstruccion] = useState(EJEMPLOS_COPILOTO[0]);

  const manejarEnviar = async (evento) => {
    evento.preventDefault();
    if (!instruccion.trim()) {
      return;
    }
    await alEnviarInstruccion(instruccion.trim());
  };

  return (
    <section className="tarjeta">
      <h2>Etapa 4 — Copiloto IA de Reglas Locales (CU-04)</h2>
      <p className="subtitulo-seccion">
        Gate 2 (Integridad Normativa): traduce lenguaje natural a JSON estructurado sin PII bajo
        politica cero retencion y bloquea conflictos con Reglas Duras (NOM-087 / capacidad / ISO
        39001).
      </p>

      {!escenarioActivo ? (
        <p className="subtitulo-seccion">Selecciona o crea un escenario primero.</p>
      ) : (
        <>
          <div className="chips-sugerencias">
            {EJEMPLOS_COPILOTO.map((ejemplo) => (
              <button
                key={ejemplo}
                type="button"
                className="chip"
                onClick={() => setInstruccion(ejemplo)}
              >
                {ejemplo}
              </button>
            ))}
          </div>

          <form onSubmit={manejarEnviar}>
            <div className="campo-formulario">
              <label htmlFor="instruccion-copiloto">Instruccion operativa del planeador</label>
              <textarea
                id="instruccion-copiloto"
                rows={3}
                value={instruccion}
                onChange={(evento) => setInstruccion(evento.target.value)}
                placeholder="Describe una restriccion local sin incluir nombres ni datos personales..."
                required
              />
            </div>
            <div className="grupo-botones">
              <button type="submit" className="boton boton-primario" disabled={estaCargando}>
                Traducir con Copiloto IA (/parse-rules)
              </button>
              <button type="button" className="boton boton-secundario" onClick={alContinuar}>
                Continuar a Motor VRP (Etapa 5)
              </button>
            </div>
          </form>

          {ultimaRespuestaParseo?.conflict_detail && (
            <div className="item-tarjeta bloqueado" style={{ marginTop: '12px' }}>
              <div className="cabecera-item">
                <strong>
                  Bloqueo Normativo: {ultimaRespuestaParseo.conflict_detail.hard_rule_violated}
                </strong>
                <span className="etiqueta-estado rojo">CONFLICTO_REGLA_DURA</span>
              </div>
              <p style={{ margin: '4px 0' }}>{ultimaRespuestaParseo.conflict_detail.explanation}</p>
              <p style={{ margin: '4px 0', fontWeight: 600 }}>
                Sugerencia valida:{' '}
                {ultimaRespuestaParseo.conflict_detail.suggested_valid_adjustment}
              </p>
            </div>
          )}

          {ultimaRespuestaParseo?.clarification_question && (
            <div className="item-tarjeta ambar" style={{ marginTop: '12px' }}>
              <div className="cabecera-item">
                <strong>Pregunta de aclaracion del Copiloto IA</strong>
                <span className="etiqueta-estado ambar">AMBIGUA</span>
              </div>
              <p style={{ margin: '4px 0' }}>{ultimaRespuestaParseo.clarification_question}</p>
            </div>
          )}

          <h3>Reglas Locales del Escenario ({reglasIa.length})</h3>
          <div className="lista-elementos">
            {reglasIa.map((regla) => (
              <div key={regla.rule_id} className="item-tarjeta">
                <div className="cabecera-item">
                  <strong>
                    {regla.rule_id} · {regla.rule_type}
                  </strong>
                  <span
                    className={`etiqueta-estado ${regla.confirmed_by_human ? 'verde' : 'azul'}`}
                  >
                    {regla.validation_status} · Confianza{' '}
                    {(regla.confidence_score * 100).toFixed(0)}%
                  </span>
                </div>
                <p style={{ margin: '4px 0' }}>{regla.human_readable_summary}</p>
                <div style={{ fontSize: '0.78rem', color: '#475569' }}>
                  Turnos:{' '}
                  {regla.target_shifts.length > 0 ? regla.target_shifts.join(', ') : 'Todos'} ·
                  Parametros: {JSON.stringify(regla.parameters)}
                </div>
                {!regla.confirmed_by_human && (
                  <div className="grupo-botones">
                    <button
                      type="button"
                      className="boton boton-esmeralda"
                      disabled={estaCargando}
                      onClick={() => alConfirmarRegla(regla.rule_id)}
                    >
                      Confirmar e Incorporar al Solver
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
