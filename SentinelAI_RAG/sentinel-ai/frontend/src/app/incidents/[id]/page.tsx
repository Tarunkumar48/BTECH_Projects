"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  Clock,
  Cpu,
  MessageSquare,
  Play,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Info,
  Wrench,
  Send,
  Terminal,
} from "lucide-react";
import { cn, formatTime, capitalise } from "@/lib/utils";
import { SEVERITY_BG, STATUS_BG } from "@/lib/constants";
import {
  getIncident,
  getIncidentEvents,
  diagnoseIncident,
  remediateIncident,
  updateIncident,
  queryRAG,
} from "@/lib/api";
import { useWS } from "@/components/providers/WebSocketProvider";
import type {
  Incident,
  IncidentEvent,
  DiagnosisResult,
  IncidentStatus,
  RAGSource,
} from "@/types";

const EVENT_ICONS: Record<string, React.ElementType> = {
  created: AlertCircle,
  status_change: Info,
  diagnosis: Sparkles,
  remediation: Wrench,
  comment: MessageSquare,
};

export default function IncidentDetailPage() {
  const params = useParams<{ id: string }>();
  const [incident, setIncident] = useState<Incident | null>(null);
  const [events, setEvents] = useState<IncidentEvent[]>([]);
  const [diagnosis, setDiagnosis] = useState<DiagnosisResult | null>(null);
  const [diagnosing, setDiagnosing] = useState(false);
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [logsInput, setLogsInput] = useState("");
  const [showLogsBox, setShowLogsBox] = useState(false);

  /* Incident-scoped RAG Q&A */
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [ragAnswer, setRagAnswer] = useState<{
    answer: string;
    sources: RAGSource[];
  } | null>(null);

  const [loading, setLoading] = useState(true);
  const { lastEvent } = useWS();

  const fetchData = useCallback(async () => {
    if (!params?.id) return;
    try {
      const [inc, evts] = await Promise.all([
        getIncident(params.id),
        getIncidentEvents(params.id),
      ]);
      setIncident(inc);
      setEvents(evts);
    } catch {
      /* handled */
    } finally {
      setLoading(false);
    }
  }, [params?.id]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  /* Auto-refresh when WS events affect this incident */
  useEffect(() => {
    if (!lastEvent || !params?.id) return;
    const d = lastEvent.data ?? {};
    if (d.id === params.id || d.incident_id === params.id) {
      fetchData();
    }
  }, [lastEvent, params?.id, fetchData]);

  const handleDiagnose = async () => {
    if (!params?.id) return;
    setDiagnosing(true);
    try {
      const result = await diagnoseIncident(
        params.id,
        logsInput.trim() || undefined,
      );
      setDiagnosis(result);
      await fetchData();
    } catch {
      /* handled */
    } finally {
      setDiagnosing(false);
    }
  };

  const handleRemediate = async (action: string) => {
    if (!params?.id) return;
    try {
      await remediateIncident(params.id, action);
      await fetchData();
    } catch {
      /* handled */
    }
  };

  const handleStatusChange = async (newStatus: IncidentStatus) => {
    if (!params?.id) return;
    setUpdatingStatus(true);
    try {
      await updateIncident(params.id, { status: newStatus });
      await fetchData();
    } catch {
      /* handled */
    } finally {
      setUpdatingStatus(false);
    }
  };

  const handleAskAI = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !incident) return;
    setAsking(true);
    try {
      const contextualQuery = `Service: ${incident.service}. Incident: ${incident.title}. Question: ${question.trim()}`;
      const res = await queryRAG(contextualQuery);
      setRagAnswer(res);
      setQuestion("");
    } catch {
      /* handled */
    } finally {
      setAsking(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-shimmer h-6 w-48 rounded" />
      </div>
    );
  }

  if (!incident) {
    return (
      <div className="text-center py-16">
        <p className="text-sentinel-text-muted">Incident not found</p>
        <Link
          href="/incidents"
          className="text-sentinel-primary text-sm mt-2 inline-block"
        >
          ← Back to incidents
        </Link>
      </div>
    );
  }

  /* Latest diagnosis event from timeline if user refreshes page */
  const latestDiagEvent = [...events]
    .reverse()
    .find((e) => e.event_type === "diagnosis");
  const persistedSources =
    (latestDiagEvent?.metadata?.sources as RAGSource[] | undefined) ?? [];
  const persistedActions =
    (latestDiagEvent?.metadata?.suggested_actions as string[] | undefined) ?? [];

  const activeSources = diagnosis?.sources ?? persistedSources;
  const activeActions = diagnosis?.suggested_actions ?? persistedActions;

  return (
    <div className="max-w-[1150px] mx-auto space-y-6">
      {/* Back link */}
      <Link
        href="/incidents"
        className="inline-flex items-center gap-1.5 text-sm text-sentinel-text-secondary hover:text-sentinel-primary transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> All Incidents
      </Link>

      {/* Header */}
      <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-6 animate-slide-up space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <h1 className="text-xl font-bold text-sentinel-text">
              {incident.title}
            </h1>
            <p className="text-sm text-sentinel-text-secondary max-w-2xl">
              {incident.description}
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <span
                className={cn(
                  "text-xs font-medium px-2.5 py-1 rounded-full border",
                  SEVERITY_BG[incident.severity],
                )}
              >
                {capitalise(incident.severity)}
              </span>
              <span
                className={cn(
                  "text-xs font-medium px-2.5 py-1 rounded-full border",
                  STATUS_BG[incident.status],
                )}
              >
                {capitalise(incident.status)}
              </span>
              <span className="text-xs text-sentinel-text-muted font-mono">
                {incident.service || "unknown-service"}
              </span>
              <span className="text-xs text-sentinel-text-muted flex items-center gap-1">
                <Clock className="w-3 h-3" />
                {formatTime(incident.created_at)}
              </span>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setShowLogsBox((v) => !v)}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-sentinel-elevated hover:bg-sentinel-hover border border-sentinel-border text-xs font-medium text-sentinel-text-secondary transition-colors cursor-pointer"
            >
              <Terminal className="w-3.5 h-3.5" />
              {showLogsBox ? "Hide Logs" : "Attach Logs"}
            </button>

            <button
              onClick={handleDiagnose}
              disabled={diagnosing}
              className={cn(
                "flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all cursor-pointer",
                diagnosing
                  ? "bg-sentinel-elevated text-sentinel-text-muted cursor-not-allowed"
                  : "bg-sentinel-primary hover:bg-sentinel-primary-hover text-white",
              )}
            >
              <Sparkles className={cn("w-4 h-4", diagnosing && "animate-spin")} />
              {diagnosing ? "Diagnosing…" : "AI Diagnose"}
            </button>

            {incident.status !== "resolved" && (
              <button
                onClick={() => handleStatusChange("resolved")}
                disabled={updatingStatus}
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-sentinel-mint/15 hover:bg-sentinel-mint/25 border border-sentinel-mint/30 text-sentinel-mint text-sm font-medium transition-colors cursor-pointer"
              >
                <CheckCircle2 className="w-4 h-4" />
                Resolve
              </button>
            )}
          </div>
        </div>

        {/* Status Transition Strip + Optional Log Input */}
        <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-sentinel-border">
          <span className="text-xs text-sentinel-text-muted mr-1">
            Workflow:
          </span>
          {(["detected", "investigating", "mitigating", "resolved"] as IncidentStatus[]).map(
            (st) => (
              <button
                key={st}
                disabled={updatingStatus || incident.status === st}
                onClick={() => handleStatusChange(st)}
                className={cn(
                  "text-xs px-2.5 py-1 rounded-md border transition-colors",
                  incident.status === st
                    ? "bg-sentinel-primary/20 border-sentinel-primary text-sentinel-primary font-medium"
                    : "bg-sentinel-elevated border-sentinel-border text-sentinel-text-secondary hover:text-sentinel-text cursor-pointer",
                )}
              >
                {capitalise(st)}
              </button>
            ),
          )}
        </div>

        {showLogsBox && (
          <div className="pt-2">
            <label className="text-xs text-sentinel-text-secondary block mb-1">
              Paste Incident Logs (included in RAG Diagnosis)
            </label>
            <textarea
              rows={4}
              value={logsInput}
              onChange={(e) => setLogsInput(e.target.value)}
              placeholder="[2026-11-26T16:15:01Z] ERROR [api-gateway] CPU throttling detected..."
              className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border font-mono text-xs text-sentinel-text outline-none focus:border-sentinel-primary"
            />
          </div>
        )}
      </div>

      {/* Two-column grid */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Timeline (3 cols) */}
        <div className="lg:col-span-3 bg-sentinel-surface border border-sentinel-border rounded-xl animate-slide-up">
          <div className="px-5 py-4 border-b border-sentinel-border flex items-center justify-between">
            <h2 className="text-base font-semibold">Incident Timeline</h2>
            <span className="text-xs text-sentinel-text-muted">
              {events.length} events
            </span>
          </div>
          <div className="p-5">
            {events.length === 0 ? (
              <p className="text-sm text-sentinel-text-muted text-center py-8">
                No events yet
              </p>
            ) : (
              <div className="relative">
                <div className="absolute left-4 top-2 bottom-2 w-px bg-sentinel-border" />

                <div className="space-y-6">
                  {events.map((evt) => {
                    const Icon = EVENT_ICONS[evt.event_type] ?? Info;
                    return (
                      <div key={evt.id} className="relative pl-10">
                        <div className="absolute left-2.5 top-1 w-3 h-3 rounded-full bg-sentinel-elevated border-2 border-sentinel-primary" />
                        <div>
                          <div className="flex items-center gap-2 mb-1">
                            <Icon className="w-3.5 h-3.5 text-sentinel-primary" />
                            <span className="text-xs font-medium text-sentinel-text-secondary uppercase">
                              {evt.event_type.replace("_", " ")}
                            </span>
                            <span className="text-xs text-sentinel-text-muted">
                              {formatTime(evt.created_at)}
                            </span>
                          </div>
                          <p className="text-sm text-sentinel-text whitespace-pre-wrap">
                            {evt.description}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Diagnosis & AI Assistant Panel (2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          {/* Root Cause */}
          <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
            <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
              <Cpu className="w-4 h-4 text-sentinel-cyan" />
              Root Cause Analysis
            </h3>
            <div className="text-sm text-sentinel-text-secondary whitespace-pre-wrap leading-relaxed max-h-64 overflow-y-auto">
              {diagnosis?.diagnosis ||
                incident.root_cause ||
                "Click 'AI Diagnose' above to run RAG analysis against your runbooks."}
            </div>
          </div>

          {/* Suggested Actions */}
          {activeActions.length > 0 && (
            <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
              <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
                <Wrench className="w-4 h-4 text-sentinel-amber" />
                Suggested Remediations
              </h3>
              <div className="space-y-2">
                {activeActions.map((action, i) => (
                  <button
                    key={i}
                    onClick={() => handleRemediate(action)}
                    className="w-full text-left flex items-center gap-3 px-3 py-2.5 rounded-lg bg-sentinel-elevated hover:bg-sentinel-hover border border-sentinel-border transition-colors text-sm group cursor-pointer"
                  >
                    <Play className="w-3.5 h-3.5 text-sentinel-mint shrink-0 group-hover:scale-110 transition-transform" />
                    <span className="text-sentinel-text-secondary group-hover:text-sentinel-text transition-colors">
                      {action}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Sources */}
          {activeSources.length > 0 && (
            <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
              <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-sentinel-primary" />
                RAG Runbook Citations
              </h3>
              <div className="space-y-3">
                {activeSources.map((src, i) => (
                  <div
                    key={i}
                    className="p-3 rounded-lg bg-sentinel-elevated border border-sentinel-border"
                  >
                    <p className="text-xs font-medium text-sentinel-primary mb-1">
                      {src.title}
                    </p>
                    <p className="text-xs text-sentinel-text-muted line-clamp-3">
                      {src.text}
                    </p>
                    <p className="text-[10px] text-sentinel-text-muted mt-1">
                      Relevance: {Math.min(100, Math.round(src.score * 100))}%
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Incident Follow-Up RAG Q&A */}
          <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 space-y-3 animate-slide-up">
            <h3 className="text-sm font-semibold flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-sentinel-primary" />
              Ask Runbook AI
            </h3>
            <form onSubmit={handleAskAI} className="flex gap-2">
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask a follow-up question…"
                className="flex-1 px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-xs text-sentinel-text outline-none focus:border-sentinel-primary"
              />
              <button
                type="submit"
                disabled={asking}
                aria-label="Send question"
                className="px-3 py-2 rounded-lg bg-sentinel-primary hover:bg-sentinel-primary-hover text-white text-xs font-medium cursor-pointer"
              >
                <Send className="w-3.5 h-3.5" />
              </button>
            </form>
            {ragAnswer && (
              <div className="p-3 rounded-lg bg-sentinel-elevated border border-sentinel-border text-xs text-sentinel-text-secondary whitespace-pre-wrap max-h-48 overflow-y-auto">
                {ragAnswer.answer}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
