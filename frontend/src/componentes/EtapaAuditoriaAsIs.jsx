import { useState } from 'react';
import { RUTAS_AS_IS_DEMO_PUEBLA } from '../constantes/catalogos.js';
import { formatearMonedaMxn, formatearPorcentaje } from '../utilidades/formateadores.js';

export default function EtapaAuditoriaAsIs({
  escenarioActivo,
  auditoriaAsIs,
  estaCargando,
  alEjecutarAuditoria,
  alContinuar,
}) {
  const [archivoAsIs, setArchivoAsIs] = useState(null);

  const manejarSubirArchivo = async (evento) => {
    evento.preventDefault();
    if (!archivoAsIs) {
      return;
    }
    await alEjecutarAuditoria(archivoAsIs);
  };

  return (
    <section className="tarjeta">
      <h2>Etapa 3 — Auditoria de Rutas Actuales As-Is (CU-03, Opcional)</h2>
      <p className="subtitulo-seccion">
        Evalua rutas disenadas manualmente contra la plantilla activa y calcula el Score de
        Estandarizacion (0-100) resaltando fallas criticas en el mapa.
      </p>

      {!escenarioActivo ? (
        <p className="subtitulo-seccion">Selecciona o crea un escenario primero.</p>
      ) : (
        <>
          <form onSubmit={manejarSubirArchivo}>
            <div className="campo-formulario">
              <label htmlFor="archivo-as-is">Cargar archivo de rutas manuales (JSON o CSV)</label>
              <input
                id="archivo-as-is"
                type="file"
                accept=".json,.csv"
                onChange={(evento) => setArchivoAsIs(evento.target.files?.[0] || null)}
              />
            </div>
            <div className="grupo-botones">
              <button
                type="submit"
                className="boton boton-primario"
                disabled={estaCargando || !archivoAsIs}
              >
                Auditar Archivo Cargado
              </button>
              <button
                type="button"
                className="boton boton-ambar"
                disabled={estaCargando}
                onClick={() => alEjecutarAuditoria(RUTAS_AS_IS_DEMO_PUEBLA)}
              >
                Auditar Rutas Manuales Demo Puebla
              </button>
              <button type="button" className="boton boton-secundario" onClick={alContinuar}>
                Omitir / Continuar a Copiloto IA (Etapa 4)
              </button>
            </div>
          </form>

          {auditoriaAsIs && (
            <>
              <div className="rejilla-metricas">
                <div className="caja-metrica">
                  <span className="etiqueta">Score Estandarizacion</span>
                  <span className="valor">{auditoriaAsIs.standardization_score} / 100</span>
                </div>
                <div className="caja-metrica">
                  <span className="etiqueta">Ocupacion promedio</span>
                  <span className="valor">
                    {formatearPorcentaje(auditoriaAsIs.avg_occupancy_pct)}
                  </span>
                </div>
                <div className="caja-metrica">
                  <span className="etiqueta">Km totales / vacio</span>
                  <span className="valor">
                    {auditoriaAsIs.total_km} / {auditoriaAsIs.deadhead_km} km
                  </span>
                </div>
                <div className="caja-metrica">
                  <span className="etiqueta">Costo diario As-Is</span>
                  <span className="valor">
                    {formatearMonedaMxn(auditoriaAsIs.estimated_daily_cost_mxn)}
                  </span>
                </div>
                <div className="caja-metrica">
                  <span className="etiqueta">Cumplimiento NOM-087</span>
                  <span className="valor">
                    {formatearPorcentaje(auditoriaAsIs.nom087_compliance_pct)}
                  </span>
                </div>
                <div className="caja-metrica">
                  <span className="etiqueta">Hallazgos detectados</span>
                  <span className="valor">{auditoriaAsIs.findings.length}</span>
                </div>
              </div>

              <h3>Hallazgos Georreferenciados</h3>
              <div className="lista-elementos">
                {auditoriaAsIs.findings.slice(0, 8).map((hallazgo) => (
                  <div
                    key={`${hallazgo.route_code}-${hallazgo.rule_violated}-${hallazgo.message}`}
                    className={`item-tarjeta ${
                      hallazgo.severity === 'CRITICA_BLOQUEANTE' ? 'bloqueado' : 'ambar'
                    }`}
                  >
                    <div className="cabecera-item">
                      <strong>
                        {hallazgo.route_code} · {hallazgo.rule_violated}
                      </strong>
                      <span
                        className={`etiqueta-estado ${
                          hallazgo.severity === 'CRITICA_BLOQUEANTE' ? 'rojo' : 'ambar'
                        }`}
                      >
                        {hallazgo.severity}
                      </span>
                    </div>
                    <div>{hallazgo.message}</div>
                  </div>
                ))}
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
