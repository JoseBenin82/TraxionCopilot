import { useState } from 'react';
import { MOTIVOS_RECHAZO } from '../constantes/catalogos.js';
import { formatearPorcentaje } from '../utilidades/formateadores.js';
import TarjetaRutaHitl from './TarjetaRutaHitl.jsx';

const ESTADOS_ADOPTADOS = new Set(['APROBADA', 'AJUSTADA']);

function ResumenExplicabilidadYAdvertencias({ explicacionRutas, advertenciasAjuste }) {
  return (
    <>
      {explicacionRutas && (
        <div className="item-tarjeta" style={{ background: '#eff6ff', borderColor: '#bfdbfe' }}>
          <strong>Resumen Ejecutivo del Copiloto IA (0% PII enviado):</strong>
          <p style={{ margin: '6px 0 0' }}>{explicacionRutas.executive_summary}</p>
        </div>
      )}
      {advertenciasAjuste.length > 0 && (
        <div className="item-tarjeta ambar">
          <strong>Advertencias tras ajuste manual en mapa:</strong>
          <ul style={{ margin: '6px 0 0', paddingLeft: '18px' }}>
            {advertenciasAjuste.map((adv) => (
              <li key={`${adv.route_code}-${adv.rule_violated}-${adv.message}`}>{adv.message}</li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}

export default function EtapaAprobacionHitl({
  escenarioActivo,
  rutasOptimizadas,
  explicacionRutas,
  advertenciasAjuste,
  estaCargando,
  alDecidirRuta,
  alAprobarEscenario,
  alContinuar,
}) {
  const [motivosPorRuta, setMotivosPorRuta] = useState({});
  const [notasPorRuta, setNotasPorRuta] = useState({});
  const [comentariosCierre, setComentariosCierre] = useState(
    'Escenario validado conforme a estandares LIPU y NOM-087.'
  );

  const listaExplicaciones = explicacionRutas ? explicacionRutas.route_explanations : [];
  const explicacionesMapa = new Map(listaExplicaciones.map((item) => [item.route_id, item]));
  const aprobadas = rutasOptimizadas.filter((ruta) =>
    ESTADOS_ADOPTADOS.has(ruta.approval_status)
  ).length;
  const tasaAdopcion =
    rutasOptimizadas.length > 0 ? (aprobadas / rutasOptimizadas.length) * 100 : 0;
  const deshabilitadoLote = estaCargando || rutasOptimizadas.length === 0;
  const estadoTexto = escenarioActivo ? escenarioActivo.status : '-';

  const manejarAprobarTodas = async () => {
    for (const ruta of rutasOptimizadas) {
      if (ruta.approval_status === 'PENDIENTE') {
        await alDecidirRuta(ruta.route_id, 'APROBADA', null, 'Aprobacion en lote por planeador');
      }
    }
  };

  const manejarCambiarMotivo = (rutaId, valor) => {
    setMotivosPorRuta((previos) => ({ ...previos, [rutaId]: valor }));
  };

  const manejarCambiarNota = (rutaId, valor) => {
    setNotasPorRuta((previos) => ({ ...previos, [rutaId]: valor }));
  };

  return (
    <section className="tarjeta">
      <h2>Etapa 6 — Explicabilidad IA y Aprobacion Human-in-the-Loop (CU-06)</h2>
      <p className="subtitulo-seccion">
        Gate 4: revisa la justificacion en espanol (/explain-route, sin PII), arrastra paradas en el
        mapa si requieres ajuste manual y registra Aprobar o Rechazar + Motivo para elevar la
        adopcion (&gt;= 70% vs. 32.9% FICO).
      </p>

      <ResumenExplicabilidadYAdvertencias
        explicacionRutas={explicacionRutas}
        advertenciasAjuste={advertenciasAjuste}
      />

      <div className="rejilla-metricas">
        <div className="caja-metrica">
          <span className="etiqueta">Adopcion actual (Meta &gt;= 70%)</span>
          <span className="valor">{formatearPorcentaje(tasaAdopcion)}</span>
        </div>
        <div className="caja-metrica">
          <span className="etiqueta">Rutas aprobadas / totales</span>
          <span className="valor">
            {aprobadas} / {rutasOptimizadas.length}
          </span>
        </div>
        <div className="caja-metrica">
          <span className="etiqueta">Estado escenario</span>
          <span className="valor">{estadoTexto}</span>
        </div>
      </div>

      <div className="grupo-botones">
        <button
          type="button"
          className="boton boton-primario"
          disabled={deshabilitadoLote}
          onClick={manejarAprobarTodas}
        >
          Aprobar Todas las Rutas Pendientes
        </button>
        <button
          type="button"
          className="boton boton-esmeralda"
          disabled={deshabilitadoLote}
          onClick={() => alAprobarEscenario(comentariosCierre)}
        >
          Aprobar Formalmente Escenario (Gate 4)
        </button>
        <button type="button" className="boton boton-secundario" onClick={alContinuar}>
          Ver Tablero de Impacto (Etapa 7)
        </button>
      </div>

      <div className="campo-formulario" style={{ marginTop: '10px' }}>
        <label htmlFor="comentarios-aprobacion-escenario">
          Comentarios de liberacion operativa
        </label>
        <input
          id="comentarios-aprobacion-escenario"
          value={comentariosCierre}
          onChange={(evento) => setComentariosCierre(evento.target.value)}
        />
      </div>

      <div className="lista-elementos">
        {rutasOptimizadas.map((ruta) => (
          <TarjetaRutaHitl
            key={ruta.route_id}
            ruta={ruta}
            explicacion={explicacionesMapa.get(ruta.route_id)}
            motivoActual={motivosPorRuta[ruta.route_id] || MOTIVOS_RECHAZO[0].valor}
            notaActual={notasPorRuta[ruta.route_id] || ''}
            estaCargando={estaCargando}
            alCambiarMotivo={manejarCambiarMotivo}
            alCambiarNota={manejarCambiarNota}
            alDecidirRuta={alDecidirRuta}
          />
        ))}
      </div>
    </section>
  );
}
