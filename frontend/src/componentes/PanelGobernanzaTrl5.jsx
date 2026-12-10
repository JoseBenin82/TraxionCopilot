import { usePaginacion } from '../hooks/usePaginacion.js';
import { formatearFechaHora, formatearPorcentaje } from '../utilidades/formateadores.js';
import GruposKpi from './ui/GruposKpi.jsx';
import Icono from './ui/Icono.jsx';
import Paginador from './ui/Paginador.jsx';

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

const obtenerFechaRegistro = (registro) => registro.timestamp;

function CabeceraFechaOrdenable({ orden, alAlternar }) {
  const ascendente = orden === 'asc';
  return (
    <th aria-sort={ascendente ? 'ascending' : 'descending'}>
      <button
        type="button"
        className="boton-orden"
        onClick={alAlternar}
        title={ascendente ? 'Orden ascendente' : 'Orden descendente'}
      >
        Fecha
        <Icono nombre={ascendente ? 'arrow-up' : 'arrow-down'} tamano={14} />
        <span className="texto-oculto">
          {ascendente ? ', orden ascendente' : ', orden descendente'}. Pulsa para invertir.
        </span>
      </button>
    </th>
  );
}

function TablaBitacora({ registros }) {
  const paginacion = usePaginacion(registros, obtenerFechaRegistro);
  return (
    <>
      <table className="tabla-datos">
        <thead>
          <tr>
            <CabeceraFechaOrdenable
              orden={paginacion.orden}
              alAlternar={paginacion.alternarOrden}
            />
            <th>Evento</th>
            <th>Actor / Rol</th>
            <th>PII Libre</th>
            <th>Hash SHA-256</th>
          </tr>
        </thead>
        <tbody>
          {paginacion.visibles.map((registro) => (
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
      <Paginador
        idControl="paginador-bitacora"
        total={paginacion.total}
        pagina={paginacion.pagina}
        tamanoPagina={paginacion.tamanoPagina}
        alCambiarPagina={paginacion.cambiarPagina}
        alCambiarTamano={paginacion.cambiarTamano}
      />
    </>
  );
}

export default function PanelGobernanzaTrl5({
  kpisServicio,
  bitacoraAuditoria,
  estaCargando,
  escenarioActivo,
  soloEscenarioActivo,
  alCambiarFiltro,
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

      {kpisServicio && <GruposKpi categorias={CATEGORIAS_KPI} datos={kpisServicio} />}

      <div className="cabecera-bitacora">
        <h3>Bitácora auditable de decisiones ({bitacoraAuditoria.length} eventos)</h3>
        {escenarioActivo && (
          <label className="filtro-bitacora">
            <input
              type="checkbox"
              checked={soloEscenarioActivo}
              disabled={estaCargando}
              onChange={(evento) => alCambiarFiltro(evento.target.checked)}
            />
            Solo escenario activo ({escenarioActivo.name})
          </label>
        )}
      </div>
      <TablaBitacora registros={bitacoraAuditoria} />
    </section>
  );
}
