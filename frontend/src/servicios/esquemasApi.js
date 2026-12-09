import { z } from 'zod';

export const esquemaPuntoGeografico = z.object({
  lat: z.number().min(-90).max(90),
  lon: z.number().min(-180).max(180),
});

export const esquemaSalud = z.object({
  status: z.enum(['healthy', 'degraded', 'unhealthy']),
  version: z.string(),
  timestamp: z.string(),
  components: z.object({
    database_postgis: z.enum(['up', 'down']),
    cartography_engine: z.enum(['up', 'down']),
    solver_ortools: z.enum(['up', 'down']),
    llm_copilot_zero_retention: z.enum(['up', 'down']),
  }),
});

export const esquemaTokenAuth = z.object({
  access_token: z.string().min(10),
  token_type: z.string(),
  expires_in: z.number(),
  actor_id: z.string(),
  role: z.string(),
  display_name: z.string(),
});

export const esquemaEscenario = z.object({
  scenario_id: z.string().uuid(),
  name: z.string(),
  client_name: z.string(),
  region: z.string(),
  status: z.string(),
  template_id: z.string().nullable().optional(),
  template_version: z.string().nullable().optional(),
  total_passengers: z.number().default(0),
  destination_name: z.string(),
  destination_location: esquemaPuntoGeografico,
  shifts: z.array(
    z.object({
      shift_id: z.string(),
      name: z.string(),
      arrival_time: z.string(),
    })
  ),
  depots: z.array(
    z.object({
      depot_id: z.string(),
      name: z.string(),
      location: esquemaPuntoGeografico,
      available_fleet: z.array(
        z.object({
          vehicle_type: z.string(),
          capacity: z.number(),
          count: z.number(),
          is_electric: z.boolean().optional(),
        })
      ),
    })
  ),
  nom087_compliant: z.boolean().default(true),
  created_by: z.string().optional(),
  created_at: z.string(),
  updated_at: z.string().optional(),
});

export const esquemaListaEscenarios = z.object({
  total: z.number(),
  items: z.array(esquemaEscenario),
});

export const esquemaRespuestaDemanda = z.object({
  scenario_id: z.string().uuid(),
  total_rows_received: z.number(),
  valid_passengers_ingested: z.number(),
  invalid_rows_isolated: z.number(),
  error_report_url: z.string().nullable().optional(),
  pii_columns_dropped: z.array(z.string()),
  privacy_compliance: z.object({
    arco_compliant: z.boolean(),
    tokenized_ids_assigned: z.boolean(),
    snapped_to_road_node: z.boolean(),
  }),
  demand_by_shift: z.array(
    z.object({
      shift_id: z.string(),
      passenger_count: z.number(),
    })
  ),
  heatmap_points: z.array(
    z.object({
      token_pasajero: z.string(),
      shift_id: z.string(),
      node_location: esquemaPuntoGeografico,
    })
  ),
});

export const esquemaPlantilla = z.object({
  template_id: z.string(),
  name: z.string(),
  profile_type: z.string(),
  objective_mode: z.string(),
  version: z.string(),
  active: z.boolean(),
  hard_rules: z.object({
    zero_overcapacity: z.literal(true),
    enforce_nom087_sct_2_2017: z.literal(true),
    enforce_lft_workday: z.literal(true),
    max_continuous_driving_minutes: z.number(),
    mandatory_rest_minutes: z.number(),
    restricted_zone_ids: z.array(z.string()).default([]),
  }),
  soft_rules: z.object({
    max_walking_radius_meters: z.number(),
    max_onboard_minutes: z.number(),
    target_occupancy_pct: z.number(),
    min_occupancy_without_justification_pct: z.number(),
    arrival_buffer_minutes: z.number(),
    ev_candidate_max_daily_km: z.number(),
  }),
});

export const esquemaExcepcionPlantilla = z.object({
  exception_id: z.string(),
  parameter_name: z.string(),
  corporate_threshold: z.number(),
  requested_value: z.number(),
  status: z.string(),
  alert_level: z.string(),
  approved_by: z.string().nullable().optional(),
});

export const esquemaAsignarPlantilla = z.object({
  scenario_id: z.string().uuid(),
  template_id: z.string(),
  template_version: z.string(),
  status: z.string(),
  exceptions: z.array(esquemaExcepcionPlantilla).default([]),
});

export const esquemaHallazgoAuditoria = z.object({
  route_code: z.string(),
  severity: z.string(),
  rule_violated: z.string(),
  message: z.string(),
  location: esquemaPuntoGeografico.nullable().optional(),
});

export const esquemaAuditoriaAsIs = z.object({
  scenario_id: z.string().uuid(),
  standardization_score: z.number(),
  total_routes: z.number(),
  total_km: z.number(),
  deadhead_km: z.number(),
  avg_occupancy_pct: z.number(),
  routes_below_65_pct: z.number(),
  walking_radius_compliance_pct: z.number(),
  otif_punctuality_pct: z.number(),
  nom087_compliance_pct: z.number(),
  estimated_daily_cost_mxn: z.number(),
  estimated_diesel_liters: z.number(),
  carbon_intensity_gco2e_pax_km: z.number(),
  findings: z.array(esquemaHallazgoAuditoria),
});

export const esquemaReglaParseada = z.object({
  rule_id: z.string(),
  rule_type: z.string(),
  target_shifts: z.array(z.string()).default([]),
  parameters: z.record(z.string(), z.unknown()),
  human_readable_summary: z.string(),
  confidence_score: z.number(),
  validation_status: z.string(),
  confirmed_by_human: z.boolean(),
});

export const esquemaRespuestaParsearReglas = z.object({
  scenario_id: z.string().uuid(),
  status: z.string(),
  pii_screened_clean: z.boolean(),
  zero_retention_policy_applied: z.boolean(),
  proposed_rules: z.array(esquemaReglaParseada).default([]),
  clarification_question: z.string().nullable().optional(),
  conflict_detail: z
    .object({
      hard_rule_violated: z.string(),
      explanation: z.string(),
      suggested_valid_adjustment: z.string(),
    })
    .nullable()
    .optional(),
});

export const esquemaParadaRuta = z.object({
  stop_id: z.string(),
  sequence: z.number(),
  name: z.string(),
  location: esquemaPuntoGeografico,
  geofence_radius_meters: z.number(),
  scheduled_arrival_time: z.string(),
  boarding_passengers_count: z.number(),
  passenger_tokens: z.array(z.string()).default([]),
  max_passenger_walking_m: z.number(),
  avg_passenger_walking_m: z.number(),
});

export const esquemaPlanRuta = z.object({
  route_id: z.string(),
  scenario_id: z.string().uuid(),
  shift_id: z.string(),
  depot_id: z.string(),
  vehicle_type: z.string(),
  vehicle_capacity: z.number(),
  assigned_passengers: z.number(),
  occupancy_pct: z.number(),
  total_km: z.number(),
  deadhead_km: z.number(),
  estimated_duration_minutes: z.number(),
  max_passenger_onboard_minutes: z.number(),
  eta_destination_time: z.string(),
  arrival_buffer_achieved_minutes: z.number(),
  standardization_score: z.number(),
  nom087_validation: z.object({
    compliant: z.boolean(),
    continuous_driving_minutes: z.number(),
    required_rest_scheduled: z.boolean(),
    operator_relay_required: z.boolean().optional(),
  }),
  ev_candidate: z.boolean(),
  ev_candidate_reason: z.string().nullable().optional(),
  carbon_intensity_gco2e_pax_km: z.number(),
  estimated_diesel_liters: z.number(),
  approval_status: z.string(),
  rejection_reason: z.string().nullable().optional(),
  geometry_polyline: z.string(),
  stops: z.array(esquemaParadaRuta),
});

export const esquemaRespuestaOptimizar = z.object({
  scenario_id: z.string().uuid(),
  objective_mode: z.string(),
  compute_time_seconds: z.number(),
  deterministic_source: z.string(),
  nom087_compliance_pct: z.number(),
  avg_standardization_score: z.number(),
  routes: z.array(esquemaPlanRuta),
});

export const esquemaExplicacionRutas = z.object({
  scenario_id: z.string().uuid(),
  pii_sent_to_llm: z.literal(false),
  executive_summary: z.string(),
  route_explanations: z.array(
    z.object({
      route_id: z.string(),
      explanation_es: z.string(),
      key_highlights: z.array(z.string()),
      nom087_status_note: z.string(),
    })
  ),
});

export const esquemaAjusteManual = z.object({
  route: esquemaPlanRuta,
  warnings: z.array(esquemaHallazgoAuditoria),
});

export const esquemaDecisionRuta = z.object({
  scenario_id: z.string().uuid(),
  route_id: z.string(),
  decision: z.string(),
  rejection_reason: z.string().nullable().optional(),
  audit_log_id: z.string().uuid(),
  scenario_adoption_rate_pct: z.number(),
  decided_by: z.string(),
  decided_at: z.string(),
});

export const esquemaTableroImpacto = z.object({
  scenario_id: z.string().uuid(),
  comparison_baseline_type: z.string(),
  operacion: z.object({
    standardization_score_before: z.number(),
    standardization_score_after: z.number(),
    units_required_before: z.number(),
    units_required_after: z.number(),
    avg_occupancy_pct_before: z.number(),
    avg_occupancy_pct_after: z.number(),
    routes_below_65_pct_after: z.number(),
    otif_punctuality_pct: z.number(),
    adoption_rate_pct: z.number(),
  }),
  finanzas: z.object({
    total_km_avoided_daily: z.number(),
    deadhead_km_reduction_pct: z.number(),
    diesel_liters_saved_monthly: z.number(),
    marginal_fuel_savings_monthly_mxn: z.number(),
    units_reduced_count: z.number(),
    total_cost_savings_monthly_mxn: z.number(),
    direct_cost_reduction_pct: z.number(),
  }),
  personas: z.object({
    nom087_lft_compliance_pct: z.number(),
    walking_radius_compliance_pct: z.number(),
    avg_onboard_minutes: z.number(),
    max_onboard_minutes: z.number(),
  }),
  planeta_asg: z.object({
    carbon_intensity_before_gco2e_pax_km: z.number(),
    carbon_intensity_after_gco2e_pax_km: z.number(),
    carbon_intensity_reduction_pct: z.number(),
    avoided_emissions_monthly_kgco2e: z.number(),
    avoided_emissions_annual_tco2e: z.number(),
    ev_candidate_routes_count: z.number(),
    ev_candidate_detection_pct: z.number(),
    ev_candidate_route_ids: z.array(z.string()),
  }),
  impacto_social: z
    .object({
      beneficiaries_served: z.number(),
      donated_km_used: z.number(),
      beneficiaries_per_donated_km: z.number(),
    })
    .nullable()
    .optional(),
});

export const esquemaPublicacionTaas = z.object({
  scenario_id: z.string().uuid(),
  published_at: z.string(),
  dispatches: z.array(
    z.object({
      target_system: z.string(),
      status: z.string(),
      external_reference_id: z.string(),
    })
  ),
});

export const esquemaRegistroAuditoria = z.object({
  audit_log_id: z.string().uuid(),
  scenario_id: z.string().uuid().nullable().optional(),
  timestamp: z.string(),
  actor_id: z.string(),
  actor_role: z.string(),
  event_type: z.string(),
  template_version: z.string().nullable().optional(),
  pii_free_verified: z.boolean(),
  payload_hash_sha256: z.string(),
  details: z.record(z.string(), z.unknown()),
});

export const esquemaKpisServicio = z.object({
  route_adoption_rate_pct: z.number(),
  deadhead_reduction_avg_pct: z.number(),
  avg_occupancy_pct: z.number(),
  nom087_compliance_pct: z.number(),
  avg_standardization_score: z.number(),
  ai_rule_translation_accuracy_pct: z.number(),
  geospatial_math_hallucination_rate_pct: z.number(),
  avg_replanning_compute_seconds_300pax: z.number(),
  arco_audit_traceability_pct: z.number(),
});
