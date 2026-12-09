import { MOTIVOS_RECHAZO } from '../constantes/catalogos.js';
import { formatearPorcentaje } from '../utilidades/formateadores.js';

const obtenerClaseEstadoRuta = (estado) => {
  if (estado === 'APROBADA' || estado === 'AJUSTADA') {
    return 'verde';
  }
  if (estado === 'RECHAZADA') {
    return 'rojo';
  }
  return 'ambar';
};

export default function TarjetaRutaHitl({
  ruta,
  explicacion,
  motivoActual,
  notaActual,
  estaCargando,
  alCambiarMotivo,
  alCambiarNota,
  alDecidirRuta,
}) {
  return (
    <div className="item-tarjeta">
      <div className="cabecera-item">
        <strong>
          {ruta.route_id} ({ruta.shift_id}) · {ruta.vehicle_type} ·{' '}
          {formatearPorcentaje(ruta.occupancy_pct)}
        </strong>
        <span className={`etiqueta-estado ${obtenerClaseEstadoRuta(ruta.approval_status)}`}>
          {ruta.approval_status}
        </span>
      </div>

      {explicacion && (
        <p style={{ margin: '4px 0', fontSize: '0.85rem' }}>{explicacion.explanation_es}</p>
      )}

      <div className="rejilla-formulario" style={{ marginTop: '8px' }}>
        <div className="campo-formulario">
          <label htmlFor={`motivo-${ruta.route_id}`}>Motivo si se rechaza</label>
          <select
            id={`motivo-${ruta.route_id}`}
            value={motivoActual}
            onChange={(evento) => alCambiarMotivo(ruta.route_id, evento.target.value)}
          >
            {MOTIVOS_RECHAZO.map((item) => (
              <option key={item.valor} value={item.valor}>
                {item.etiqueta}
              </option>
            ))}
          </select>
        </div>
        <div className="campo-formulario">
          <label htmlFor={`nota-${ruta.route_id}`}>Nota operativa</label>
          <input
            id={`nota-${ruta.route_id}`}
            value={notaActual}
            placeholder="Observacion opcional..."
            onChange={(evento) => alCambiarNota(ruta.route_id, evento.target.value)}
          />
        </div>
      </div>

      <div className="grupo-botones">
        <button
          type="button"
          className="boton boton-esmeralda"
          disabled={estaCargando}
          onClick={() => alDecidirRuta(ruta.route_id, 'APROBADA', null, notaActual)}
        >
          Aprobar
        </button>
        <button
          type="button"
          className="boton boton-peligro"
          disabled={estaCargando}
          onClick={() => alDecidirRuta(ruta.route_id, 'RECHAZADA', motivoActual, notaActual)}
        >
          Rechazar con Motivo
        </button>
      </div>
    </div>
  );
}
