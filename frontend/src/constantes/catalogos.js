export const ROLES_RBAC = [
  {
    rol: 'PLANEADOR',
    usuarioId: 'planeador.puebla',
    etiqueta: 'Planeador de Rutas',
    descripcion: 'Carga demanda, configura reglas, optimiza y aprueba rutas.',
  },
  {
    rol: 'SUPERVISOR',
    usuarioId: 'supervisor.operaciones',
    etiqueta: 'Supervisor de Operaciones',
    descripcion: 'Autoriza excepciones ambar y libera publicacion TaaS.',
  },
  {
    rol: 'COMERCIAL_CSO',
    usuarioId: 'comercial.asg',
    etiqueta: 'Comercial y Sostenibilidad (CSO)',
    descripcion: 'Consulta tablero financiero, emisiones GHG y rutas EV.',
  },
  {
    rol: 'ADMIN_TAAS',
    usuarioId: 'admin.taas',
    etiqueta: 'Administrador TaaS',
    descripcion: 'Gestiona plantillas maestras, RBAC y auditoria integral.',
  },
  {
    rol: 'FUNDACION_TRAXION',
    usuarioId: 'coord.fundacion',
    etiqueta: 'Fundacion TRAXION',
    descripcion: 'Opera el modo social Movilidad con Causa (CU-09).',
  },
  {
    rol: 'SISTEMA_EXTERNO',
    usuarioId: 'conector.bustracker',
    etiqueta: 'Sistema Externo TaaS',
    descripcion: 'Consume manifiestos y geocercas aprobados via REST.',
  },
];

export const ETAPAS_FLUJO = [
  { id: 1, codigo: 'CU-01', titulo: 'Demanda y ARCO', subtitulo: 'Gate 1: PII Drop' },
  { id: 2, codigo: 'CU-02', titulo: 'Plantilla', subtitulo: 'Reglas duras y blandas' },
  { id: 3, codigo: 'CU-03', titulo: 'Auditoria As-Is', subtitulo: 'Score 0-100 actual' },
  { id: 4, codigo: 'CU-04', titulo: 'Copiloto IA', subtitulo: 'Gate 2: /parse-rules' },
  { id: 5, codigo: 'CU-05', titulo: 'Motor VRP', subtitulo: 'Gate 3: OR-Tools + NOM-087' },
  { id: 6, codigo: 'CU-06', titulo: 'Aprobacion HITL', subtitulo: 'Gate 4: Explicabilidad' },
  { id: 7, codigo: 'CU-07', titulo: 'Impacto y ASG', subtitulo: 'Balanced Scorecard' },
  { id: 8, codigo: 'CU-08', titulo: 'Exportacion TaaS', subtitulo: 'Gate 5: Ecosistema' },
];

export const MOTIVOS_RECHAZO = [
  { valor: 'OBRA_VIAL_TEMPORAL', etiqueta: 'Obra vial temporal en corredor' },
  { valor: 'CALLE_ESTRECHA_AUTOBUS', etiqueta: 'Calle estrecha no apta para autobus' },
  { valor: 'ACUERDO_COMERCIAL_ESPECIAL', etiqueta: 'Acuerdo comercial especial con cliente' },
  { valor: 'INSEGURIDAD_PARADA', etiqueta: 'Inseguridad reportada en punto de parada' },
  { valor: 'OTRO', etiqueta: 'Otro motivo operativo documentado' },
];

export const SISTEMAS_TAAS = [
  { valor: 'ETA_APP', etiqueta: 'ETA App (Pasajeros)' },
  { valor: 'SCHOOLS_APP', etiqueta: 'Schools App (Escolar)' },
  { valor: 'BUSTRACKER', etiqueta: 'Bustracker (Torre de Control)' },
  { valor: 'SIGI', etiqueta: 'SIGI (ISO 39001 / Seguridad Vial)' },
];

export const EJEMPLOS_COPILOTO = [
  'En turno nocturno no poner paradas en el tramo norte por falta de alumbrado y llegar 20 minutos antes de entrada.',
  'Ajustar el radio maximo de caminata a 500 metros en el turno matutino.',
  'En calle estrecha del turno vespertino solo van, no meter autobus.',
  'Permitir conducir 6 horas seguidas sin descanso para cubrir el turno doble.',
];

export const ZONAS_RESTRINGIDAS_MAPA = [
  {
    id: 'ZONA-ISO39001-PUE-CRUCE-FERREO',
    nombre: 'Cruce Ferreo Industrial (ISO 39001)',
    poligono: [
      [19.0825, -98.248],
      [19.0825, -98.239],
      [19.0775, -98.239],
      [19.0775, -98.248],
    ],
  },
  {
    id: 'ZONA-ISO39001-PUE-TRAMO-NORTE',
    nombre: 'Tramo Norte Sin Alumbrado (Nocturno)',
    poligono: [
      [19.118, -98.235],
      [19.118, -98.21],
      [19.106, -98.21],
      [19.106, -98.235],
    ],
  },
];

export const ESCENARIO_DEMO_PUEBLA = {
  name: 'Corredor Automotriz Puebla — 3 Turnos',
  client_name: 'Planta Industrial Puebla Norte',
  region: 'Puebla',
  destination_name: 'Puerta Principal Planta Puebla',
  destination_location: { lat: 19.1265, lon: -98.2485 },
  shifts: [
    { shift_id: 'TURNO_1', name: 'Matutino 06:00 h', arrival_time: '06:00' },
    { shift_id: 'TURNO_2', name: 'Vespertino 14:00 h', arrival_time: '14:00' },
    { shift_id: 'TURNO_3', name: 'Nocturno 22:00 h', arrival_time: '22:00' },
  ],
  depots: [
    {
      depot_id: 'PATIO-PUE-NORTE',
      name: 'Patio Base Puebla Norte',
      location: { lat: 19.115, lon: -98.262 },
      available_fleet: [
        { vehicle_type: 'AUTOBUS_45', capacity: 45, count: 4, is_electric: false },
        { vehicle_type: 'VAN_20', capacity: 20, count: 3, is_electric: false },
      ],
    },
    {
      depot_id: 'PATIO-PUE-SUR',
      name: 'Patio Base Puebla Sur',
      location: { lat: 19.0185, lon: -98.202 },
      available_fleet: [
        { vehicle_type: 'AUTOBUS_40', capacity: 40, count: 4, is_electric: true },
        { vehicle_type: 'VAN_15', capacity: 15, count: 3, is_electric: false },
      ],
    },
  ],
};

export const RUTAS_AS_IS_DEMO_PUEBLA = {
  routes: [
    {
      route_code: 'RUTA-MANUAL-01',
      shift_id: 'TURNO_1',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-SUR',
      planned_departure_time: '05:20',
      stops: [
        {
          sequence: 1,
          name: 'Sanctorum Dispersion Norte',
          location: { lat: 19.1045, lon: -98.258 },
          assigned_passengers: 12,
          max_walking_distance_m: 1150,
        },
        {
          sequence: 2,
          name: 'Cuautlancingo Avenida',
          location: { lat: 19.091, lon: -98.2735 },
          assigned_passengers: 11,
          max_walking_distance_m: 920,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-02',
      shift_id: 'TURNO_1',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-NORTE',
      planned_departure_time: '04:55',
      stops: [
        {
          sequence: 1,
          name: 'Bosques San Sebastian',
          location: { lat: 19.077, lon: -98.151 },
          assigned_passengers: 13,
          max_walking_distance_m: 880,
        },
        {
          sequence: 2,
          name: 'La Margarita Sur',
          location: { lat: 19.012, lon: -98.1815 },
          assigned_passengers: 12,
          max_walking_distance_m: 1080,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-03',
      shift_id: 'TURNO_1',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-SUR',
      planned_departure_time: '05:05',
      stops: [
        {
          sequence: 1,
          name: 'Cholula Periferico',
          location: { lat: 19.063, lon: -98.301 },
          assigned_passengers: 10,
          max_walking_distance_m: 1240,
        },
        {
          sequence: 2,
          name: 'Angelopolis Poniente',
          location: { lat: 19.0315, lon: -98.2345 },
          assigned_passengers: 9,
          max_walking_distance_m: 1020,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-04-NOM087',
      shift_id: 'TURNO_2',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-SUR',
      planned_departure_time: '13:10',
      stops: [
        {
          sequence: 1,
          name: 'Cruce Ferreo Industrial',
          location: { lat: 19.08, lon: -98.2435 },
          assigned_passengers: 14,
          max_walking_distance_m: 780,
        },
        {
          sequence: 2,
          name: 'Amozoc Poniente',
          location: { lat: 19.048, lon: -98.118 },
          assigned_passengers: 13,
          max_walking_distance_m: 1120,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-05',
      shift_id: 'TURNO_2',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-SUR',
      planned_departure_time: '13:05',
      stops: [
        {
          sequence: 1,
          name: 'Parque Finsa Acceso',
          location: { lat: 19.124, lon: -98.251 },
          assigned_passengers: 14,
          max_walking_distance_m: 690,
        },
        {
          sequence: 2,
          name: 'Cuautlancingo Sur',
          location: { lat: 19.091, lon: -98.2735 },
          assigned_passengers: 12,
          max_walking_distance_m: 960,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-06',
      shift_id: 'TURNO_3',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-SUR',
      planned_departure_time: '21:15',
      stops: [
        {
          sequence: 1,
          name: 'Tramo Norte Sin Alumbrado',
          location: { lat: 19.112, lon: -98.222 },
          assigned_passengers: 15,
          max_walking_distance_m: 1050,
        },
        {
          sequence: 2,
          name: 'La Margarita Sur',
          location: { lat: 19.012, lon: -98.1815 },
          assigned_passengers: 11,
          max_walking_distance_m: 990,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-07',
      shift_id: 'TURNO_3',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-SUR',
      planned_departure_time: '21:05',
      stops: [
        {
          sequence: 1,
          name: 'Cholula Periferico',
          location: { lat: 19.063, lon: -98.301 },
          assigned_passengers: 12,
          max_walking_distance_m: 850,
        },
        {
          sequence: 2,
          name: 'Bosques San Sebastian',
          location: { lat: 19.077, lon: -98.151 },
          assigned_passengers: 12,
          max_walking_distance_m: 910,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-08',
      shift_id: 'TURNO_2',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-SUR',
      planned_departure_time: '13:00',
      stops: [
        {
          sequence: 1,
          name: 'Sanctorum Norte',
          location: { lat: 19.1045, lon: -98.258 },
          assigned_passengers: 14,
          max_walking_distance_m: 810,
        },
        {
          sequence: 2,
          name: 'Angelopolis Poniente',
          location: { lat: 19.0315, lon: -98.2345 },
          assigned_passengers: 10,
          max_walking_distance_m: 890,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-09',
      shift_id: 'TURNO_3',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-NORTE',
      planned_departure_time: '21:05',
      stops: [
        {
          sequence: 1,
          name: 'Amozoc Poniente',
          location: { lat: 19.048, lon: -98.118 },
          assigned_passengers: 13,
          max_walking_distance_m: 970,
        },
        {
          sequence: 2,
          name: 'Parque Industrial Finsa',
          location: { lat: 19.124, lon: -98.251 },
          assigned_passengers: 11,
          max_walking_distance_m: 840,
        },
      ],
    },
    {
      route_code: 'RUTA-MANUAL-10',
      shift_id: 'TURNO_1',
      vehicle_type: 'AUTOBUS_45',
      vehicle_capacity: 45,
      depot_id: 'PATIO-PUE-SUR',
      planned_departure_time: '05:00',
      stops: [
        {
          sequence: 1,
          name: 'Amozoc Poniente',
          location: { lat: 19.048, lon: -98.118 },
          assigned_passengers: 15,
          max_walking_distance_m: 950,
        },
        {
          sequence: 2,
          name: 'Parque Industrial Finsa',
          location: { lat: 19.124, lon: -98.251 },
          assigned_passengers: 13,
          max_walking_distance_m: 870,
        },
      ],
    },
  ],
};
