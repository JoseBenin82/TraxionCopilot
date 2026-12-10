import { formatearFechaHora, formatearPorcentaje } from '../utilidades/formateadores.js';

const CATEGORIAS_KPI = [
  {
    id: 'operacion',
    titulo: 'Operación y rentabilidad',
    metricas: [
      {
        etiqueta: 'Adopción de rutas (meta ≥ 70%)',
        valor: (k) => formatearPorcentaje(k.route_adoption_rate_pct),
      },
      {
        etiqueta: 'Reducción km vacío',
        valor: (k) => formatearPorcentaje(k.deadhead_reduction_avg_pct),
      },
      { etiqueta: 'Ocupación promedio', valor: (k) => formatearPorcentaje(k.avg_occupancy_pct) },
    ],
  },
  {
    id: 'personas',
    titulo: 'Personas y seguridad vial',
    metricas: [
      {
        etiqueta: 'Cumplimiento NOM-087',
        valor: (k) => formatearPorcentaje(k.nom087_compliance_pct),
      },
      {
        etiqueta: 'Score de estandarización',
        valor: (k) => `${k.avg_standardization_score} / 100`,
      },
    ],
  },
  {
    id: 'gobernanza',
    titulo: 'Gobernanza de IA',
    metricas: [
      {
        etiqueta: 'Precisión de reglas IA',
        valor: (k) => formatearPorcentaje(k.ai_rule_translation_accuracy_pct),
      },
      {
        etiqueta: 'Alucinación matemática',
        valor: (k) => formatearPorcentaje(k.geospatial_math_hallucination_rate_pct),
      },
      {
        etiqueta: 'Tiempo de cómputo',
        valor: (k) => `${k.avg_replanning_compute_seconds_300pax} s`,
      },
      {
        etiqueta: 'Trazabilidad ARCO',
        valor: (k) => formatearPorcentaje(k.arco_audit_traceability_pct),
      },
    ],
  },
];

function MetricasPorCategoria({ kpis }) {
  return (
    <div className="grupos-kpi">
      {CATEGORIAS_KPI.map((categoria) => (
        <section key={categoria.id} className={`grupo-kpi categoria-${categoria.id}`}>
          <h3 className="titulo-grupo-kpi">{categoria.titulo}</h3>
          <div className="rejilla-metricas">
            {categoria.metricas.map((metrica) => (
              <div key={metrica.etiqueta} className="caja-metrica">
                <span className="etiqueta">{metrica.etiqueta}</span>
                <span className="valor">{metrica.valor(kpis)}</span>
              </div>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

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
          <h2>Gobernanza IA Responsable y KPIs del Servicio</h2>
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

      {kpisServicio && <MetricasPorCategoria kpis={kpisServicio} />}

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
