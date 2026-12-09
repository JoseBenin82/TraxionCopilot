import { formatearFechaHora, formatearPorcentaje } from '../utilidades/formateadores.js';

export default function PanelGobernanzaTrl5({
  kpisServicio,
  bitacoraAuditoria,
  estaCargando,
  alActualizar,
}) {
  return (
    <section className="tarjeta">
      <div className="cabecera-item">
        <div>
          <h2>Gobernanza IA Responsable y KPIs del Servicio (TRL 5)</h2>
          <p className="subtitulo-seccion">
            Evidencia auditable ARCO / ISO 27001, trazabilidad de decisiones humanas y metricas
            agregadas de validacion.
          </p>
        </div>
        <button
          type="button"
          className="boton boton-primario"
          onClick={alActualizar}
          disabled={estaCargando}
        >
          Actualizar Metricas y Bitacora
        </button>
      </div>

      {kpisServicio && (
        <div className="rejilla-metricas">
          <div className="caja-metrica">
            <span className="etiqueta">Adopcion rutas (Meta &gt;= 70%)</span>
            <span className="valor">
              {formatearPorcentaje(kpisServicio.route_adoption_rate_pct)}
            </span>
          </div>
          <div className="caja-metrica">
            <span className="etiqueta">Reduccion km vacio</span>
            <span className="valor">
              {formatearPorcentaje(kpisServicio.deadhead_reduction_avg_pct)}
            </span>
          </div>
          <div className="caja-metrica">
            <span className="etiqueta">Ocupacion promedio</span>
            <span className="valor">{formatearPorcentaje(kpisServicio.avg_occupancy_pct)}</span>
          </div>
          <div className="caja-metrica">
            <span className="etiqueta">Cumplimiento NOM-087</span>
            <span className="valor">{formatearPorcentaje(kpisServicio.nom087_compliance_pct)}</span>
          </div>
          <div className="caja-metrica">
            <span className="etiqueta">Score promedio</span>
            <span className="valor">{kpisServicio.avg_standardization_score} / 100</span>
          </div>
          <div className="caja-metrica">
            <span className="etiqueta">Precision reglas IA</span>
            <span className="valor">
              {formatearPorcentaje(kpisServicio.ai_rule_translation_accuracy_pct)}
            </span>
          </div>
          <div className="caja-metrica">
            <span className="etiqueta">Alucinacion matematica</span>
            <span className="valor">
              {formatearPorcentaje(kpisServicio.geospatial_math_hallucination_rate_pct)}
            </span>
          </div>
          <div className="caja-metrica">
            <span className="etiqueta">Tiempo computo promedio</span>
            <span className="valor">{kpisServicio.avg_replanning_compute_seconds_300pax} s</span>
          </div>
          <div className="caja-metrica">
            <span className="etiqueta">Trazabilidad ARCO</span>
            <span className="valor">
              {formatearPorcentaje(kpisServicio.arco_audit_traceability_pct)}
            </span>
          </div>
        </div>
      )}

      <h3>Bitacora Auditable de Decisiones ({bitacoraAuditoria.length} eventos)</h3>
      <table className="tabla-datos">
        <thead>
          <tr>
            <th>Fecha</th>
            <th>Evento</th>
            <th>Actor / Rol</th>
            <th>PII Libre</th>
            <th>Hash SHA-256</th>
          </tr>
        </thead>
        <tbody>
          {bitacoraAuditoria.map((registro) => (
            <tr key={registro.audit_log_id}>
              <td>{formatearFechaHora(registro.timestamp)}</td>
              <td>
                <strong>{registro.event_type}</strong>
              </td>
              <td>
                {registro.actor_id} ({registro.actor_role})
              </td>
              <td>
                <span
                  className={`etiqueta-estado ${registro.pii_free_verified ? 'verde' : 'rojo'}`}
                >
                  {registro.pii_free_verified ? 'Verificado' : 'Alerta'}
                </span>
              </td>
              <td>
                <code>{registro.payload_hash_sha256.slice(0, 14)}...</code>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
