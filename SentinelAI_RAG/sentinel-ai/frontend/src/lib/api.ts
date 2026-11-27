import type {
  Incident,
  IncidentCreate,
  IncidentUpdate,
  IncidentEvent,
  Runbook,
  RunbookCreate,
  Metric,
  HealthSummary,
  TimeseriesPoint,
  AnomalySimulateResponse,
  RAGResponse,
  DiagnosisResult,
} from "@/types";
import { API_BASE } from "./constants";

/* ================================================================
   Generic fetch wrapper
   ================================================================ */

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });

  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${body || res.statusText}`);
  }

  // 204 No Content
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

/* ================================================================
   Incidents
   ================================================================ */

export async function getIncidents(params?: {
  status?: string;
  severity?: string;
  service?: string;
}): Promise<Incident[]> {
  const qs = new URLSearchParams();
  if (params?.status) qs.set("status", params.status);
  if (params?.severity) qs.set("severity", params.severity);
  if (params?.service) qs.set("service", params.service);
  const q = qs.toString();
  return request<Incident[]>(`/api/incidents${q ? `?${q}` : ""}`);
}

export async function getIncident(id: string): Promise<Incident> {
  return request<Incident>(`/api/incidents/${id}`);
}

export async function createIncident(data: IncidentCreate): Promise<Incident> {
  return request<Incident>("/api/incidents", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updateIncident(
  id: string,
  data: IncidentUpdate,
): Promise<Incident> {
  return request<Incident>(`/api/incidents/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export async function getIncidentEvents(id: string): Promise<IncidentEvent[]> {
  return request<IncidentEvent[]>(`/api/incidents/${id}/events`);
}

export async function diagnoseIncident(
  id: string,
  logs?: string,
): Promise<DiagnosisResult> {
  return request<DiagnosisResult>(`/api/incidents/${id}/diagnose`, {
    method: "POST",
    body: logs ? JSON.stringify({ logs }) : undefined,
  });
}

export async function remediateIncident(
  id: string,
  action: string,
): Promise<Record<string, unknown>> {
  return request(`/api/incidents/${id}/remediate`, {
    method: "POST",
    body: JSON.stringify({ action }),
  });
}

/* ================================================================
   Runbooks
   ================================================================ */

export async function getRunbooks(category?: string): Promise<Runbook[]> {
  const q = category ? `?category=${category}` : "";
  return request<Runbook[]>(`/api/runbooks${q}`);
}

export async function getRunbook(id: string): Promise<Runbook> {
  return request<Runbook>(`/api/runbooks/${id}`);
}

export async function createRunbook(data: RunbookCreate): Promise<Runbook> {
  return request<Runbook>("/api/runbooks", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function deleteRunbook(id: string): Promise<void> {
  return request<void>(`/api/runbooks/${id}`, { method: "DELETE" });
}

/* ================================================================
   Metrics
   ================================================================ */

export async function getMetrics(params?: {
  service?: string;
  limit?: number;
}): Promise<Metric[]> {
  const qs = new URLSearchParams();
  if (params?.service) qs.set("service", params.service);
  if (params?.limit) qs.set("limit", String(params.limit));
  const q = qs.toString();
  return request<Metric[]>(`/api/metrics${q ? `?${q}` : ""}`);
}

export async function getHealthSummary(): Promise<HealthSummary> {
  return request<HealthSummary>("/api/metrics/health");
}

export async function getMetricsTimeseries(params?: {
  service?: string;
  limit?: number;
}): Promise<TimeseriesPoint[]> {
  const qs = new URLSearchParams();
  if (params?.service) qs.set("service", params.service);
  if (params?.limit) qs.set("limit", String(params.limit));
  const q = qs.toString();
  return request<TimeseriesPoint[]>(`/api/metrics/timeseries${q ? `?${q}` : ""}`);
}

/* ================================================================
   ML Anomaly Detection & Simulator
   ================================================================ */

export async function simulateAnomaly(params: {
  service?: string;
  pattern?: "cpu_spike" | "db_exhaustion" | "latency_spike" | "memory_leak";
}): Promise<AnomalySimulateResponse> {
  return request<AnomalySimulateResponse>("/api/anomaly/simulate", {
    method: "POST",
    body: JSON.stringify(params),
  });
}

export async function scoreLogs(params: {
  logs: string[];
  service?: string;
  auto_create?: boolean;
}): Promise<Record<string, unknown>> {
  return request("/api/anomaly/score-logs", {
    method: "POST",
    body: JSON.stringify(params),
  });
}

/* ================================================================
   RAG
   ================================================================ */

export async function queryRAG(question: string): Promise<RAGResponse> {
  return request<RAGResponse>("/api/rag/query", {
    method: "POST",
    body: JSON.stringify({ question }),
  });
}

export async function ingestDocument(data: {
  title: string;
  content: string;
  category?: string;
}): Promise<Record<string, unknown>> {
  return request("/api/rag/ingest", {
    method: "POST",
    body: JSON.stringify(data),
  });
}
