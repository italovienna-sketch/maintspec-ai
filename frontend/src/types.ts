export type Language = "en" | "pt-BR";

export type CriticalityLevel = "CRITICAL" | "HIGH" | "MEDIUM" | "STANDARD";

export interface PageCitation {
  field_group: string;
  item_label: string;
  source_page: number;
  source_quote: string;
}

export interface SafetyLotoStep {
  step_number: number;
  action: string;
  energy_source: string;
  required_ppe: string;
  verification_method: string;
  mandatory: boolean;
  source_page: number;
  source_quote: string;
}

export interface TorqueSpec {
  component: string;
  fastener: string;
  torque_value: number;
  unit: "Nm" | "ft-lb" | "in-lb";
  notes: string;
  source_page: number;
  source_quote: string;
}

export interface MaintenanceInterval {
  task: string;
  component: string;
  interval_value: number;
  interval_unit: "hours" | "days" | "weeks" | "months" | "years" | "cycles";
  priority: CriticalityLevel;
  source_page: number;
  source_quote: string;
}

export interface SparePartItem {
  part_code: string;
  description: string;
  quantity: number;
  unit: string;
  criticality: CriticalityLevel;
  source_page: number;
  source_quote: string;
}

export interface TroubleshootingRule {
  fault_code: string;
  symptom: string;
  probable_cause: string;
  corrective_action: string;
  source_page: number;
  source_quote: string;
}

export interface MaintenanceSpec {
  document_id: string;
  title: string;
  equipment_model: string;
  revision: string;
  applicable_standards: string[];
  summary: string;
  source_filename: string;
  page_count: number;
  loto_steps: SafetyLotoStep[];
  torque_specs: TorqueSpec[];
  maintenance_intervals: MaintenanceInterval[];
  spare_parts_bom: SparePartItem[];
  troubleshooting_rules: TroubleshootingRule[];
  citations: PageCitation[];
}

export interface ExtractionTelemetry {
  execution_mode: "llm_gemini" | "llm_openai" | "deterministic";
  parser_backend: string;
  model_name: string | null;
  parse_ms: number;
  extract_ms: number;
  total_ms: number;
  p50_ms: number;
  p95_ms: number;
  schema_valid: boolean;
  retries_used: number;
  citation_count: number;
  warning: string | null;
}

export interface ExtractionResponse {
  spec: MaintenanceSpec;
  telemetry: ExtractionTelemetry;
}

export interface SampleManualInfo {
  manual_id: string;
  filename: string;
  document_id: string;
  title: string;
  equipment_model: string;
  revision: string;
  applicable_standards: string[];
  page_count: number;
  file_size_bytes: number;
}

export interface EvalSummary {
  generated_at: string;
  execution_mode: string;
  parser_backend: string;
  manuals_evaluated: number;
  threshold_pct: number;
  passed: boolean;
  metrics: {
    pydantic_schema_pass_rate: number;
    torque_and_interval_exact_match: number;
    mandatory_safety_step_recall: number;
    page_citation_faithfulness: number;
    bom_sku_recall: number;
    fault_code_recall: number;
    latency_p50_ms: number;
    latency_p95_ms: number;
  };
}

export interface TelemetryEndpointResponse {
  execution_mode: string;
  model_name: string | null;
  parser_preference: string;
  latency: {
    total_runs: number;
    window_size: number;
    p50_ms: number;
    p95_ms: number;
  };
  eval_summary: EvalSummary | null;
}
