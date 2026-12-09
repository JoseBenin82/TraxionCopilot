const formateadorMonedaMxn = new Intl.NumberFormat('es-MX', {
  style: 'currency',
  currency: 'MXN',
  maximumFractionDigits: 0,
});

const formateadorNumero = new Intl.NumberFormat('es-MX', {
  maximumFractionDigits: 2,
});

const formateadorFechaHora = new Intl.DateTimeFormat('es-MX', {
  dateStyle: 'short',
  timeStyle: 'medium',
});

export function formatearMonedaMxn(valor) {
  return formateadorMonedaMxn.format(Number(valor || 0));
}

export function formatearNumero(valor) {
  return formateadorNumero.format(Number(valor || 0));
}

export function formatearPorcentaje(valor) {
  return `${Number(valor || 0).toFixed(1)}%`;
}

export function formatearFechaHora(isoTexto) {
  if (!isoTexto) {
    return '-';
  }
  const fecha = new Date(isoTexto);
  if (Number.isNaN(fecha.getTime())) {
    return isoTexto;
  }
  return formateadorFechaHora.format(fecha);
}

const leerDeltaPolilinea = (cadena, inicio) => {
  let indice = inicio;
  let resultado = 0;
  let desplazamiento = 0;
  while (indice < cadena.length) {
    const bloque = cadena.charCodeAt(indice) - 63;
    indice += 1;
    resultado |= (bloque & 0x1f) << desplazamiento;
    desplazamiento += 5;
    if (bloque < 0x20) {
      break;
    }
  }
  const delta = resultado & 1 ? ~(resultado >> 1) : resultado >> 1;
  return { delta, siguienteIndice: indice };
};

export function decodificarPolilinea(cadena) {
  if (!cadena) {
    return [];
  }
  const puntos = [];
  let indice = 0;
  let latitud = 0;
  let longitud = 0;
  while (indice < cadena.length) {
    const pasoLat = leerDeltaPolilinea(cadena, indice);
    const pasoLon = leerDeltaPolilinea(cadena, pasoLat.siguienteIndice);
    indice = pasoLon.siguienteIndice;
    latitud += pasoLat.delta;
    longitud += pasoLon.delta;
    puntos.push([latitud / 1e5, longitud / 1e5]);
  }
  return puntos;
}

export function descargarArchivoTexto(contenido, nombreArchivo, tipoMime) {
  const bloque = new Blob([contenido], { type: tipoMime });
  const enlaceTemporal = URL.createObjectURL(bloque);
  const elemento = document.createElement('a');
  elemento.href = enlaceTemporal;
  elemento.download = nombreArchivo;
  document.body.appendChild(elemento);
  elemento.click();
  document.body.removeChild(elemento);
  URL.revokeObjectURL(enlaceTemporal);
}

const CLUSTERS_DEMO_PUEBLA = [
  [19.1045, -98.258],
  [19.091, -98.2735],
  [19.077, -98.151],
  [19.012, -98.1815],
  [19.063, -98.301],
  [19.0315, -98.2345],
  [19.124, -98.251],
  [19.048, -98.118],
];

const TURNOS_DEMO = ['TURNO_1', 'TURNO_2', 'TURNO_3'];

export function construirArchivoCsvDemoPuebla() {
  const filas = ['id_empleado,nombre_completo,telefono,curp,lat,lon,turno,sede_destino'];
  for (let indice = 1; indice <= 296; indice += 1) {
    const [latBase, lonBase] = CLUSTERS_DEMO_PUEBLA[(indice - 1) % CLUSTERS_DEMO_PUEBLA.length];
    const desplazamientoLat = (((indice * 37) % 11) - 5) * 0.00045;
    const desplazamientoLon = (((indice * 53) % 11) - 5) * 0.00045;
    const lat = (latBase + desplazamientoLat).toFixed(6);
    const lon = (lonBase + desplazamientoLon).toFixed(6);
    const turno = TURNOS_DEMO[(indice - 1) % TURNOS_DEMO.length];
    const codigo = String(indice).padStart(4, '0');
    filas.push(
      `EMP-${codigo},Colaborador Demo ${indice},222555${codigo},DEMO900101HPL0${codigo},${lat},${lon},${turno},Planta Puebla`
    );
  }
  filas.push(
    'EMP-0297,Registro Invalido Uno,2221112233,XXXX900101HPL00297,abc,-98.20,TURNO_1,Planta Puebla'
  );
  filas.push(
    'EMP-0298,Registro Invalido Dos,2221112244,XXXX900101HPL00298,95.5,-98.20,TURNO_2,Planta Puebla'
  );
  filas.push(
    'EMP-0299,Registro Fuera Poligono,2221112255,XXXX900101HPL00299,25.6866,-100.3161,TURNO_3,Planta Puebla'
  );
  filas.push('EMP-0300,Registro Vacio,2221112266,XXXX900101HPL00300,,,TURNO_1,Planta Puebla');
  return new File([filas.join('\n')], 'padron_puebla_300_pasajeros.csv', { type: 'text/csv' });
}
