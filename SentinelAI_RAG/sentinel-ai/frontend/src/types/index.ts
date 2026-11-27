/* ================================================================
   SentinelAI — Shared TypeScript interfaces
   Must mirror the Pydantic models in backend/app/models/
   ================================================================ */

// ---- Incidents -------------------------------------------------

export type Severity = "critical" | "high" | "medium" | "low";
export type IncidentStatus = "detected" | "investigating" | "mitigating" | "resolved";

export interface Incident {
  id: string;
  title: string;
  description: string;
  severity: Severity;
  status: IncidentStatus;
  source: string;
  root_cause: string;
  remediation: string;
  service: string;
  created_at: string;
  updated_at: string;
  resolved_at: string;
}

export interface IncidentCreate {
  title: string;
  description?: string;
  severity: Severity;
  service?: string;
  source?: string;
}

export interface IncidentUpdate {
  status?: IncidentStatus;
  root_cause?: string;
  remediation?: string;
}

export interface IncidentEvent {
  id: string;
  incident_id: string;
  event_type: string;
  description: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

// ---- Runbooks --------------------------------------------------

export interface Runbook {
  id: string;
  title: string;
  content: string;
  category: string;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface RunbookCreate {
  title: string;
  content: string;
  category?: string;
  tags?: string[];
}

// ---- Metrics ---------------------------------------------------

export interface Metric {
  id: number;
  service: string;
  metric_name: string;
  value: number;
  timestamp: string;
}

export interface HealthSummary {
  total_incidents: number;
  by_severity: Record<Severity, number>;
  by_status: Record<IncidentStatus, number>;
  services: ServiceHealth[];
}

export interface ServiceHealth {
  name: string;
  status: "healthy" | "degraded" | "critical" | "unknown";
  incident_count: number;
  latest_incident?: string | null;
}

export interface TimeseriesPoint {
  time: string;
  latency: number;
  errors: number;
}

export interface AnomalySimulateResponse {
  ml_result: {
    is_anomaly: boolean;
    score: number;
    details: string;
    parsed_lines: number;
    features: Record<string, number>;
  };
  incident: Incident;
  logs_injected: string[];
}

// ---- RAG -------------------------------------------------------

export interface RAGQuery {
  question: string;
}

export interface RAGResponse {
  answer: string;
  sources: RAGSource[];
}

export interface RAGSource {
  title: string;
  text: string;
  score: number;
}

export interface DiagnosisResult {
  diagnosis: string;
  sources: RAGSource[];
  suggested_actions: string[];
  confidence?: number;
}

// ---- WebSocket Events ------------------------------------------

export interface WSEvent {
  type:
    | "incident_created"
    | "incident_updated"
    | "diagnosis_complete"
    | "remediation_executed"
    | "anomaly_detected";
  data: Record<string, unknown>;
}

// ---- UI State --------------------------------------------------

export interface NavItem {
  label: string;
  href: string;
  icon: string;
  badge?: number;
}
