import { z } from 'zod';

export const ACCIONES_AGENTE = Object.freeze({
  responderDato: 'ANSWER_SERVICE_QUESTION',
  darDireccion: 'PROVIDE_ADDRESS',
  usarColonia: 'USE_NEIGHBORHOOD',
  excluir: 'EXCLUDE',
});

const esquemaSemaforo = z.enum(['VERDE', 'AMARILLO', 'ROJO']);

const esquemaAccion = z.enum(Object.values(ACCIONES_AGENTE));

export const esquemaAlertaRegla = z.object({
  route_id: z.string().nullable().optional(),
  rule: z.string(),
  rule_type: z.enum(['DURA', 'BLANDA']),
  traffic_light: esquemaSemaforo,
  actual_value: z.number().nullable().optional(),
  limit: z.number().nullable().optional(),
  message: z.string(),
  requires_supervisor_exception: z.boolean(),
});

const esquemaRegistroPendiente = z.object({
  row: z.number().int().min(1),
  reason: z.string(),
  shift_id: z.string().nullable().optional(),
  neighborhood_hint: z.string().nullable().optional(),
});

export const esquemaRespuestaChatAgente = z.object({
  agent_state: z.enum([
    'FALTA_DATO_SERVICIO',
    'FALTA_UBICACION',
    'LISTO_PARA_OPTIMIZAR',
    'REGLA_NO_CUMPLIBLE',
    'COMPLETO',
  ]),
  assistant_message: z.string(),
  missing_service_data: z.string().nullable().optional(),
  pending_items: z.array(esquemaRegistroPendiente).default([]),
  excluded_items: z.array(esquemaRegistroPendiente).default([]),
  options: z.array(esquemaAccion).default([]),
  suggested_answers: z.array(z.string()).default([]),
  risk_flags: z.array(z.object({ row: z.number().int().min(1), type: z.string() })).default([]),
  rule_alerts: z.array(esquemaAlertaRegla).default([]),
  traffic_light: esquemaSemaforo.nullable().optional(),
  ready_to_optimize: z.boolean(),
  intent: z.string().nullable().optional(),
  confidence: z.number().min(0).max(1).nullable().optional(),
  llm_used: z.boolean(),
  pii_sent_to_llm: z.boolean(),
});

export const esquemaRespuestaCasoTraxion = z.object({
  scenario_id: z.string().uuid(),
  total_collaborators: z.number().int(),
  optimized_passengers: z.number().int(),
  units_total: z.number().int(),
  units_by_type: z.record(z.string(), z.number().int()),
  stops_total: z.number().int(),
  max_onboard_minutes: z.number().int().nullable(),
  onboard_limit_minutes: z.number().int(),
  agent_questions: z.array(
    z.object({
      row: z.number().int().nullable().optional(),
      service_data: z.string().nullable().optional(),
      question: z.string(),
      options: z.array(esquemaAccion).default([]),
    })
  ),
  routes: z.array(
    z.object({
      route_id: z.string(),
      vehicle_type: z.string(),
      vehicle_capacity: z.number().int(),
      assigned_passengers: z.number().int(),
      occupancy_pct: z.number(),
      stops: z.number().int(),
      max_onboard_minutes: z.number().int(),
      traffic_light: esquemaSemaforo,
    })
  ),
  rule_alerts: z.array(esquemaAlertaRegla),
  traffic_light: esquemaSemaforo,
  summary: z.string(),
});
