import { useState } from 'react';
import { SISTEMAS_TAAS } from '../constantes/catalogos.js';
import { formatearFechaHora } from '../utilidades/formateadores.js';

const ROLES_PUBLICACION = new Set(['SUPERVISOR', 'ADMIN_TAAS', 'SISTEMA_EXTERNO']);
const ESTADOS_APROBADOS = new Set(['APROBADO', 'PUBLICADO_TAAS']);

export default function EtapaExportacionTaas({
  escenarioActivo,
  rolActual,
  resultadoPublicacion,
  estaCargando,
  alDescargarArtefacto,
  alPublicarTaas,
}) {
  const [sistemasSeleccionados, setSistemasSeleccionados] = useState(['ETA_APP', 'BUSTRACKER']);

  const estaAprobado = Boolean(escenarioActivo && ESTADOS_APROBADOS.has(escenarioActivo.status));
  const puedePublicarRol = ROLES_PUBLICACION.has(rolActual);
  const sinAccionDescarga = estaCargando || !escenarioActivo;
  const sinAccionPublicar =
    sinAccionDescarga || sistemasSeleccionados.length === 0 || !puedePublicarRol;

  const alternarSistema = (sistema) => {
    setSistemasSeleccionados((previos) =>
      previos.includes(sistema) ? previos.filter((item) => item !== sistema) : [...previos, sistema]
    );
  };

  return (
    <section className="tarjeta">
      <h2>Etapa 8 — Exportacion y Publicacion TaaS (CU-08)</h2>
      <p className="subtitulo-seccion">
        Gate 5: la exportacion y publicacion hacia ETA App, Schools App, Bustracker y SIGI exige
        escenario en estado APROBADO y 0 alertas NOM-087.
      </p>

      <div className={`item-tarjeta ${estaAprobado ? '' : 'bloqueado'}`}>
        <strong>Estado de Gate 5:</strong>{' '}
        {estaAprobado
          ? `Desbloqueado — Escenario en estado ${escenarioActivo.status} con 100% cumplimiento NOM-087.`
          : 'Bloqueado — Aprueba formalmente el escenario en la Etapa 6 antes de exportar o publicar.'}
      </div>

      <h3>1. Descarga de Artefactos Estandar</h3>
      <div className="grupo-botones">
        <button
          type="button"
          className="boton boton-primario"
          disabled={sinAccionDescarga}
          onClick={() => alDescargarArtefacto('manifiesto', 'csv')}
        >
          Descargar Manifiesto CSV
        </button>
        <button
          type="button"
          className="boton boton-secundario"
          disabled={sinAccionDescarga}
          onClick={() => alDescargarArtefacto('manifiesto', 'json')}
        >
          Descargar Manifiesto JSON
        </button>
        <button
          type="button"
          className="boton boton-esmeralda"
          disabled={sinAccionDescarga}
          onClick={() => alDescargarArtefacto('geojson', 'json')}
        >
          Descargar Trazos y Geocercas GeoJSON
        </button>
        <button
          type="button"
          className="boton boton-secundario"
          disabled={sinAccionDescarga}
          onClick={() => alDescargarArtefacto('flota', 'csv')}
        >
          Descargar Asignacion de Flota CSV
        </button>
      </div>

      <h3>2. Publicacion Directa al Ecosistema TRAXION</h3>
      <div className="controles-capas-mapa">
        {SISTEMAS_TAAS.map((sistema) => (
          <label key={sistema.valor}>
            <input
              type="checkbox"
              checked={sistemasSeleccionados.includes(sistema.valor)}
              onChange={() => alternarSistema(sistema.valor)}
            />
            {sistema.etiqueta}
          </label>
        ))}
      </div>

      <div className="grupo-botones">
        <button
          type="button"
          className="boton boton-esmeralda"
          disabled={sinAccionPublicar}
          onClick={() => alPublicarTaas(sistemasSeleccionados)}
        >
          Publicar Escenario via API REST TaaS
        </button>
        {!puedePublicarRol && (
          <span className="subtitulo-seccion">
            Cambia al rol Supervisor de Operaciones o Admin TaaS en el encabezado para publicar.
          </span>
        )}
      </div>

      {resultadoPublicacion && (
        <div className="lista-elementos">
          <h3>Confirmacion de Despachos TaaS</h3>
          <p className="subtitulo-seccion">
            Publicado en: {formatearFechaHora(resultadoPublicacion.published_at)}
          </p>
          {resultadoPublicacion.dispatches.map((despacho) => (
            <div key={despacho.external_reference_id} className="item-tarjeta">
              <strong>{despacho.target_system}</strong> · Estado:{' '}
              <span className="etiqueta-estado verde">{despacho.status}</span> · Referencia:{' '}
              <code>{despacho.external_reference_id}</code>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
