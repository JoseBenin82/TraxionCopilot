import {
  formatearMonedaMxn,
  formatearNumero,
  formatearPorcentaje,
} from '../utilidades/formateadores.js';

export default function EtapaTableroImpacto({
  tableroImpacto,
  estaCargando,
  alRecargarTablero,
  alDescargarReporte,
  alContinuar,
}) {
  if (!tableroImpacto) {
    return (
      <section className="tarjeta">
        <h2>Etapa 7 — Tablero de Impacto Financiero, Operativo y ASG (CU-07)</h2>
        <p className="subtitulo-seccion">
          Ejecuta primero la optimizacion determinista (Etapa 5) para consolidar el Balanced
          Scorecard Antes vs. Despues.
        </p>
        <button
          type="button"
          className="boton boton-primario"
          onClick={alRecargarTablero}
          disabled={estaCargando}
        >
          Consultar Tablero de Impacto
        </button>
      </section>
    );
  }

  const {
    operacion,
    finanzas,
    personas,
    planeta_asg: planeta,
    impacto_social: social,
  } = tableroImpacto;

  return (
    <section className="tarjeta">
      <h2>Etapa 7 — Tablero Balanced Scorecard TRAXION (Antes vs. Despues)</h2>
      <p className="subtitulo-seccion">
        Comparativa contra {tableroImpacto.comparison_baseline_type}. Separa ahorro marginal en
        combustible del ahorro total cuando se reducen unidades activas.
      </p>

      <div className="grupo-botones">
        <button
          type="button"
          className="boton boton-primario"
          disabled={estaCargando}
          onClick={() => alDescargarReporte('csv')}
        >
          Exportar Reporte Ejecutivo CSV
        </button>
        <button
          type="button"
          className="boton boton-secundario"
          disabled={estaCargando}
          onClick={() => alDescargarReporte('json')}
        >
          Exportar Reporte JSON (ASG / Licitacion)
        </button>
        <button type="button" className="boton boton-esmeralda" onClick={alContinuar}>
          Ir a Exportacion y Publicacion TaaS (Etapa 8)
        </button>
      </div>

      <div className="rejilla-bsc">
        <article className="tarjeta-bsc">
          <h3>Operacion</h3>
          <p>
            Score Estandarizacion: <strong>{operacion.standardization_score_before}</strong> -&gt;{' '}
            <strong>{operacion.standardization_score_after} / 100</strong>
          </p>
          <p>
            Unidades requeridas: <strong>{operacion.units_required_before}</strong> -&gt;{' '}
            <strong>{operacion.units_required_after}</strong>
          </p>
          <p>
            Ocupacion promedio:{' '}
            <strong>{formatearPorcentaje(operacion.avg_occupancy_pct_before)}</strong> -&gt;{' '}
            <strong>{formatearPorcentaje(operacion.avg_occupancy_pct_after)}</strong>
          </p>
          <p>
            Puntualidad teorica OTIF:{' '}
            <strong>{formatearPorcentaje(operacion.otif_punctuality_pct)}</strong> · Adopcion:{' '}
            <strong>{formatearPorcentaje(operacion.adoption_rate_pct)}</strong>
          </p>
        </article>

        <article className="tarjeta-bsc finanzas">
          <h3>Finanzas</h3>
          <p>
            Km evitados diarios:{' '}
            <strong>{formatearNumero(finanzas.total_km_avoided_daily)} km</strong> (Reduccion vacio:{' '}
            <strong>{formatearPorcentaje(finanzas.deadhead_km_reduction_pct)}</strong>)
          </p>
          <p>
            Diesel ahorrado mensual:{' '}
            <strong>{formatearNumero(finanzas.diesel_liters_saved_monthly)} L</strong>
          </p>
          <p>
            Ahorro marginal combustible/mes:{' '}
            <strong>{formatearMonedaMxn(finanzas.marginal_fuel_savings_monthly_mxn)}</strong>
          </p>
          <p>
            Ahorro costo total/mes ({finanzas.units_reduced_count} unidades reducidas):{' '}
            <strong>{formatearMonedaMxn(finanzas.total_cost_savings_monthly_mxn)}</strong>
          </p>
        </article>

        <article className="tarjeta-bsc personas">
          <h3>Personas y Seguridad Vial</h3>
          <p>
            Cumplimiento NOM-087 y LFT:{' '}
            <strong>{formatearPorcentaje(personas.nom087_lft_compliance_pct)}</strong>
          </p>
          <p>
            Pasajeros dentro de radio caminata:{' '}
            <strong>{formatearPorcentaje(personas.walking_radius_compliance_pct)}</strong>
          </p>
          <p>
            Tiempo promedio / maximo a bordo: <strong>{personas.avg_onboard_minutes} min</strong> /{' '}
            <strong>{personas.max_onboard_minutes} min</strong>
          </p>
        </article>

        <article className="tarjeta-bsc planeta">
          <h3>Planeta y ASG (GHG Protocol)</h3>
          <p>
            Intensidad carbono: <strong>{planeta.carbon_intensity_before_gco2e_pax_km}</strong>{' '}
            -&gt; <strong>{planeta.carbon_intensity_after_gco2e_pax_km} gCO2e/pax-km</strong> (
            {formatearPorcentaje(planeta.carbon_intensity_reduction_pct)} reduccion)
          </p>
          <p>
            Emisiones evitadas:{' '}
            <strong>{formatearNumero(planeta.avoided_emissions_monthly_kgco2e)} kg/mes</strong> (
            <strong>{planeta.avoided_emissions_annual_tco2e} tCO2e/anio</strong>)
          </p>
          <p>
            Rutas candidatas EV: <strong>{planeta.ev_candidate_routes_count}</strong> (
            {planeta.ev_candidate_route_ids.join(', ') || 'Ninguna'})
          </p>
        </article>

        {social && (
          <article className="tarjeta-bsc social">
            <h3>Impacto Social — Movilidad con Causa (CU-09)</h3>
            <p>
              Beneficiarios atendidos: <strong>{social.beneficiaries_served} personas</strong>
            </p>
            <p>
              Kilometros donados utilizados: <strong>{social.donated_km_used} km</strong>
            </p>
            <p>
              Eficiencia social:{' '}
              <strong>{social.beneficiaries_per_donated_km} personas / km</strong>
            </p>
          </article>
        )}
      </div>
    </section>
  );
}
