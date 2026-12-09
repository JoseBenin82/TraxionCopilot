import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { ENTORNO } from '../configuracion/entorno.js';
import { ZONAS_RESTRINGIDAS_MAPA } from '../constantes/catalogos.js';
import { decodificarPolilinea } from '../utilidades/formateadores.js';

const COLORES_RUTA = ['#0f766e', '#1d4ed8', '#7c3aed', '#0369a1', '#047857', '#4f46e5'];

const crearIconoCircular = (colorFondo, etiqueta) =>
  L.divIcon({
    className: 'marcador-personalizado-trax',
    html: `<div style="background:${colorFondo};color:#fff;border:2px solid #fff;border-radius:999px;width:24px;height:24px;display:flex;align-items:center;justify-content:center;font-size:10px;font-weight:700;box-shadow:0 1px 4px rgba(0,0,0,0.35);">${etiqueta}</div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });

const dibujarBaseEscenario = (capa, escenario) => {
  if (!escenario) {
    return;
  }
  const destino = escenario.destination_location;
  L.marker([destino.lat, destino.lon], {
    icon: crearIconoCircular('#0b1f3a', 'P'),
  })
    .bindPopup(`Sede Destino: ${escenario.destination_name}`)
    .addTo(capa);

  for (const patio of escenario.depots || []) {
    L.marker([patio.location.lat, patio.location.lon], {
      icon: crearIconoCircular('#d97706', 'B'),
    })
      .bindPopup(`Patio Base: ${patio.name}`)
      .addTo(capa);
  }
};

const dibujarZonasRestringidas = (capa) => {
  for (const zona of ZONAS_RESTRINGIDAS_MAPA) {
    L.polygon(zona.poligono, {
      color: '#b91c1c',
      weight: 2,
      dashArray: '6,4',
      fillColor: '#ef4444',
      fillOpacity: 0.22,
    })
      .bindPopup(`Zona Restringida: ${zona.nombre}`)
      .addTo(capa);
  }
};

const dibujarMapaCalor = (capa, resultadoDemanda) => {
  const puntos = resultadoDemanda?.heatmap_points || [];
  for (const punto of puntos) {
    L.circleMarker([punto.node_location.lat, punto.node_location.lon], {
      radius: 4,
      color: '#2563eb',
      fillColor: '#3b82f6',
      fillOpacity: 0.45,
      weight: 1,
    })
      .bindPopup(`Token: ${punto.token_pasajero} (${punto.shift_id})`)
      .addTo(capa);
  }
};

const dibujarHallazgosAntes = (capa, auditoriaAsIs) => {
  const hallazgos = auditoriaAsIs?.findings || [];
  for (const hallazgo of hallazgos) {
    if (!hallazgo.location) {
      continue;
    }
    L.circleMarker([hallazgo.location.lat, hallazgo.location.lon], {
      radius: 9,
      color: '#991b1b',
      fillColor: '#dc2626',
      fillOpacity: 0.72,
      weight: 2,
    })
      .bindPopup(`${hallazgo.route_code} — ${hallazgo.rule_violated}: ${hallazgo.message}`)
      .addTo(capa);
  }
};

const dibujarRutasOptimizadas = (capa, rutas, permitirArrastre, alMoverParada) => {
  rutas.forEach((ruta, indice) => {
    const color = ruta.ev_candidate ? '#0d9488' : COLORES_RUTA[indice % COLORES_RUTA.length];
    const puntosLinea = decodificarPolilinea(ruta.geometry_polyline);
    if (puntosLinea.length >= 2) {
      L.polyline(puntosLinea, { color, weight: 4, opacity: 0.88 })
        .bindPopup(
          `${ruta.route_id} (${ruta.vehicle_type}) · Ocupacion ${ruta.occupancy_pct}% · Score ${ruta.standardization_score}`
        )
        .addTo(capa);
    }
    for (const parada of ruta.stops) {
      const marcador = L.marker([parada.location.lat, parada.location.lon], {
        draggable: permitirArrastre,
        icon: crearIconoCircular(color, String(parada.sequence)),
      })
        .bindPopup(
          `${ruta.route_id} · ${parada.name} (${parada.boarding_passengers_count} pax · caminata max ${parada.max_passenger_walking_m} m)`
        )
        .addTo(capa);
      if (permitirArrastre && alMoverParada) {
        marcador.on('dragend', (evento) => {
          const posicion = evento.target.getLatLng();
          alMoverParada(ruta.route_id, parada.stop_id, posicion.lat, posicion.lng);
        });
      }
    }
  });
};

export default function MapaRutasInteractivo({
  escenarioActivo,
  resultadoDemanda,
  auditoriaAsIs,
  rutasOptimizadas,
  permitirArrastreParadas,
  alMoverParada,
}) {
  const contenedorRef = useRef(null);
  const mapaRef = useRef(null);
  const capasRef = useRef(null);

  const [verCalor, setVerCalor] = useState(true);
  const [verAntes, setVerAntes] = useState(true);
  const [verDespues, setVerDespues] = useState(true);
  const [verZonas, setVerZonas] = useState(true);

  useEffect(() => {
    if (!contenedorRef.current || mapaRef.current) {
      return undefined;
    }
    const mapa = L.map(contenedorRef.current).setView(
      [ENTORNO.latitudInicialMapa, ENTORNO.longitudInicialMapa],
      ENTORNO.zoomInicialMapa
    );
    L.tileLayer(ENTORNO.urlMosaicoMapa, { attribution: ENTORNO.atribucionMapa }).addTo(mapa);
    const grupoCapas = L.layerGroup().addTo(mapa);
    mapaRef.current = mapa;
    capasRef.current = grupoCapas;
    return () => {
      mapa.remove();
      mapaRef.current = null;
      capasRef.current = null;
    };
  }, []);

  useEffect(() => {
    const mapa = mapaRef.current;
    const grupo = capasRef.current;
    if (!mapa || !grupo) {
      return;
    }
    grupo.clearLayers();
    if (verZonas) {
      dibujarZonasRestringidas(grupo);
    }
    if (verCalor) {
      dibujarMapaCalor(grupo, resultadoDemanda);
    }
    if (verAntes) {
      dibujarHallazgosAntes(grupo, auditoriaAsIs);
    }
    if (verDespues) {
      dibujarRutasOptimizadas(grupo, rutasOptimizadas, permitirArrastreParadas, alMoverParada);
    }
    dibujarBaseEscenario(grupo, escenarioActivo);
    if (escenarioActivo?.destination_location) {
      mapa.setView(
        [escenarioActivo.destination_location.lat, escenarioActivo.destination_location.lon],
        ENTORNO.zoomInicialMapa
      );
    }
  }, [
    escenarioActivo,
    resultadoDemanda,
    auditoriaAsIs,
    rutasOptimizadas,
    verCalor,
    verAntes,
    verDespues,
    verZonas,
    permitirArrastreParadas,
    alMoverParada,
  ]);

  return (
    <section className="tarjeta" aria-label="Mapa interactivo Antes y Despues">
      <h2>Mapa Geoespacial Interactivo (Antes vs. Despues)</h2>
      <p className="subtitulo-seccion">
        {permitirArrastreParadas
          ? 'Modo ajuste activo: arrastra cualquier parada numerada para revalidar radio de caminata, NOM-087 y zonas ISO 39001 en tiempo real.'
          : 'Visualiza demanda anonimizada (azul), hallazgos As-Is (rojo), zonas ISO 39001 y rutas estandarizadas.'}
      </p>

      <div className="controles-capas-mapa">
        <label>
          <input
            type="checkbox"
            checked={verCalor}
            onChange={(evento) => setVerCalor(evento.target.checked)}
          />
          Demanda anonimizada
        </label>
        <label>
          <input
            type="checkbox"
            checked={verAntes}
            onChange={(evento) => setVerAntes(evento.target.checked)}
          />
          Hallazgos Antes (As-Is)
        </label>
        <label>
          <input
            type="checkbox"
            checked={verDespues}
            onChange={(evento) => setVerDespues(evento.target.checked)}
          />
          Rutas Despues (OR-Tools)
        </label>
        <label>
          <input
            type="checkbox"
            checked={verZonas}
            onChange={(evento) => setVerZonas(evento.target.checked)}
          />
          Zonas ISO 39001
        </label>
      </div>

      <div ref={contenedorRef} className="contenedor-mapa" />
    </section>
  );
}
