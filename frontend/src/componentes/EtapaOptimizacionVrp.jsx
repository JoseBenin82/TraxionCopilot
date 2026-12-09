import { useState } from 'react';
import { formatearPorcentaje } from '../utilidades/formateadores.js';

export default function EtapaOptimizacionVrp({
  escenarioActivo,
  plantillas,
  resultadoOptimizacion,
  rutasOptimizadas,
  estaCargando,
  alOptimizar,
  alContinuar,
}) {
  const [proveedorCartografia, setProveedorCartografia] = useState('OSRM');
  const [usarTraficoHistorico, setUsarTraficoHistorico] = useState(true);
  const [maxUnidadesDonadas, setMaxUnidadesDonadas] = useState(3);
  const [maxKmDonados, setMaxKmDonados] = useState(120);

  const plantillaActiva = plantillas.find(
    (item) => item.template_id === escenarioActivo?.template_id
  );
  const esModoSocial = plantillaActiva?.objective_mode === 'MAXIMIZAR_BENEFICIARIOS';

  const manejarOptimizar = async (evento) => {
    evento.preventDefault();
    await alOptimizar({
      proveedorCartografia,
      usarTraficoHistorico,
      presupuestoSocial: esModoSocial
        ? {
            max_donated_units: Number(maxUnidadesDonadas),
            max_donated_km: Number(maxKmDonados),
          }
        : null,
    });
  };

  return (
    <section className="tarjeta">
      <h2>Etapa 5 — Motor Determinista VRP y Validacion NOM-087 (CU-05)</h2>
      <p className="subtitulo-seccion">
        Gate 3 (0% alucinacion matematica): Clustering geoespacial (scikit-learn) + CVRPTW (Google
        OR-Tools) + Validador bloqueante NOM-087/LFT + Deteccion de rutas EV (&lt; 120 km/dia).
      </p>

      {!escenarioActivo ? (
        <p className="subtitulo-seccion">Selecciona o crea un escenario primero.</p>
      ) : (
        <>
          <form onSubmit={manejarOptimizar}>
            <div className="rejilla-formulario">
              <div className="campo-formulario">
                <label htmlFor="selector-cartografia">Motor cartografico</label>
                <select
                  id="selector-cartografia"
                  value={proveedorCartografia}
                  onChange={(evento) => setProveedorCartografia(evento.target.value)}
                >
                  <option value="OSRM">OSRM (con respaldo vial local)</option>
                  <option value="GOOGLE_ROUTES">Google Routes API</option>
                </select>
              </div>
              <div className="campo-formulario">
                <label htmlFor="check-trafico">Matriz de trafico</label>
                <label style={{ display: 'flex', gap: '8px', alignItems: 'center', marginTop: 8 }}>
                  <input
                    id="check-trafico"
                    type="checkbox"
                    checked={usarTraficoHistorico}
                    onChange={(evento) => setUsarTraficoHistorico(evento.target.checked)}
                  />
                  Aplicar trafico historico por turno
                </label>
              </div>
            </div>

            {esModoSocial && (
              <div className="item-tarjeta" style={{ marginBottom: '10px' }}>
                <strong>Modo Movilidad con Causa activo (CU-09):</strong> maximiza beneficiarios
                atendidos dentro del presupuesto donado.
                <div className="rejilla-formulario" style={{ marginTop: '8px' }}>
                  <div className="campo-formulario">
                    <label htmlFor="unidades-donadas">Maximo unidades donadas</label>
                    <input
                      id="unidades-donadas"
                      type="number"
                      min={1}
                      max={20}
                      value={maxUnidadesDonadas}
                      onChange={(evento) => setMaxUnidadesDonadas(evento.target.value)}
                    />
                  </div>
                  <div className="campo-formulario">
                    <label htmlFor="km-donados">Maximo km donados</label>
                    <input
                      id="km-donados"
                      type="number"
                      min={10}
                      max={1000}
                      value={maxKmDonados}
                      onChange={(evento) => setMaxKmDonados(evento.target.value)}
                    />
                  </div>
                </div>
              </div>
            )}

            <div className="grupo-botones">
              <button type="submit" className="boton boton-esmeralda" disabled={estaCargando}>
                {estaCargando ? 'Calculando rutas...' : 'Generar Rutas Estandarizadas (OR-Tools)'}
              </button>
              <button
                type="button"
                className="boton boton-secundario"
                onClick={alContinuar}
                disabled={rutasOptimizadas.length === 0}
              >
                Ir a Explicacion y Aprobacion HITL (Etapa 6)
              </button>
            </div>
          </form>

          {resultadoOptimizacion && (
            <div className="rejilla-metricas">
              <div className="caja-metrica">
                <span className="etiqueta">Tiempo de computo</span>
                <span className="valor">{resultadoOptimizacion.compute_time_seconds} s</span>
              </div>
              <div className="caja-metrica">
                <span className="etiqueta">Cumplimiento NOM-087</span>
                <span className="valor">
                  {formatearPorcentaje(resultadoOptimizacion.nom087_compliance_pct)}
                </span>
              </div>
              <div className="caja-metrica">
                <span className="etiqueta">Score promedio</span>
                <span className="valor">
                  {resultadoOptimizacion.avg_standardization_score} / 100
                </span>
              </div>
              <div className="caja-metrica">
                <span className="etiqueta">Rutas generadas</span>
                <span className="valor">{resultadoOptimizacion.routes.length}</span>
              </div>
            </div>
          )}

          {rutasOptimizadas.length > 0 && (
            <table className="tabla-datos">
              <thead>
                <tr>
                  <th>Ruta</th>
                  <th>Turno</th>
                  <th>Unidad</th>
                  <th>Ocupacion</th>
                  <th>Km / Vacio</th>
                  <th>Score</th>
                  <th>EV</th>
                </tr>
              </thead>
              <tbody>
                {rutasOptimizadas.map((ruta) => (
                  <tr key={ruta.route_id}>
                    <td>
                      <strong>{ruta.route_id}</strong>
                    </td>
                    <td>{ruta.shift_id}</td>
                    <td>{ruta.vehicle_type}</td>
                    <td>{formatearPorcentaje(ruta.occupancy_pct)}</td>
                    <td>
                      {ruta.total_km} / {ruta.deadhead_km}
                    </td>
                    <td>{ruta.standardization_score}</td>
                    <td>
                      <span className={`etiqueta-estado ${ruta.ev_candidate ? 'verde' : 'azul'}`}>
                        {ruta.ev_candidate ? 'Candidata EV' : 'Diesel'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </section>
  );
}
