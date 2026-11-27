"use client";

import { useEffect, useState, useCallback, Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Plus, Search, ChevronRight, X } from "lucide-react";
import { cn, timeAgo, capitalise } from "@/lib/utils";
import { SEVERITY_BG, STATUS_COLORS, SERVICES } from "@/lib/constants";
import { getIncidents, createIncident } from "@/lib/api";
import { useWS } from "@/components/providers/WebSocketProvider";
import type { Incident, Severity } from "@/types";

function IncidentsListInner() {
  const searchParams = useSearchParams();
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterSeverity, setFilterSeverity] = useState<string>("");
  const [filterStatus, setFilterStatus] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState(searchParams.get("q") ?? "");

  /* Create incident modal state */
  const [showCreate, setShowCreate] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState<Severity>("high");
  const [service, setService] = useState<string>(SERVICES[0]);

  const { lastEvent } = useWS();

  const fetchData = useCallback(async () => {
    try {
      const data = await getIncidents({
        severity: filterSeverity || undefined,
        status: filterStatus || undefined,
      });
      setIncidents(data);
    } catch {
      /* keep current */
    } finally {
      setLoading(false);
    }
  }, [filterSeverity, filterStatus]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  useEffect(() => {
    if (lastEvent) {
      fetchData();
    }
  }, [lastEvent, fetchData]);

  useEffect(() => {
    const q = searchParams.get("q");
    if (q !== null) setSearchQuery(q);
  }, [searchParams]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    setSubmitting(true);
    try {
      await createIncident({
        title: title.trim(),
        description: description.trim(),
        severity,
        service,
        source: "manual",
      });
      setTitle("");
      setDescription("");
      setShowCreate(false);
      await fetchData();
    } catch {
      /* handled */
    } finally {
      setSubmitting(false);
    }
  };

  const filtered = incidents.filter((i) =>
    searchQuery
      ? i.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        i.service.toLowerCase().includes(searchQuery.toLowerCase()) ||
        i.description.toLowerCase().includes(searchQuery.toLowerCase())
      : true,
  );

  return (
    <div className="max-w-[1200px] mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-sentinel-text">Incidents</h1>
          <p className="text-sm text-sentinel-text-secondary mt-1">
            {incidents.length} total ·{" "}
            {incidents.filter((i) => i.status !== "resolved").length} active
          </p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-sentinel-primary hover:bg-sentinel-primary-hover text-white text-sm font-medium transition-colors cursor-pointer"
        >
          <Plus className="w-4 h-4" /> New Incident
        </button>
      </div>

      {/* Create Incident Modal */}
      {showCreate && (
        <div
          className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="create-incident-title"
        >
          <form
            onSubmit={handleCreate}
            className="w-full max-w-lg bg-sentinel-surface border border-sentinel-border rounded-2xl p-6 space-y-4 shadow-2xl animate-slide-up"
          >
            <div className="flex items-center justify-between">
              <h2
                id="create-incident-title"
                className="text-lg font-semibold text-sentinel-text"
              >
                Report New Incident
              </h2>
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="text-sentinel-text-muted hover:text-sentinel-text"
                aria-label="Close modal"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className="text-xs text-sentinel-text-secondary block mb-1">
                  Title
                </label>
                <input
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. High CPU utilization on api-gateway"
                  className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text outline-none focus:border-sentinel-primary"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-sentinel-text-secondary block mb-1">
                    Severity
                  </label>
                  <select
                    value={severity}
                    onChange={(e) => setSeverity(e.target.value as Severity)}
                    className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text outline-none"
                  >
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>
                </div>

                <div>
                  <label className="text-xs text-sentinel-text-secondary block mb-1">
                    Service
                  </label>
                  <select
                    value={service}
                    onChange={(e) => setService(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text outline-none"
                  >
                    {SERVICES.map((svc) => (
                      <option key={svc} value={svc}>
                        {svc}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="text-xs text-sentinel-text-secondary block mb-1">
                  Description / Symptoms
                </label>
                <textarea
                  rows={4}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Describe error messages, affected endpoints, or metrics…"
                  className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text outline-none focus:border-sentinel-primary resize-y"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="px-4 py-2 rounded-lg text-sm text-sentinel-text-secondary hover:text-sentinel-text"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="px-4 py-2 rounded-lg bg-sentinel-primary hover:bg-sentinel-primary-hover text-white text-sm font-medium transition-colors cursor-pointer"
              >
                {submitting ? "Creating…" : "Create Incident"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-sentinel-surface border border-sentinel-border text-sm flex-1 min-w-[200px] max-w-sm">
          <Search className="w-4 h-4 text-sentinel-text-muted" />
          <input
            type="text"
            placeholder="Search incidents…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="bg-transparent outline-none text-sentinel-text placeholder:text-sentinel-text-muted flex-1"
          />
        </div>

        <select
          value={filterSeverity}
          onChange={(e) => setFilterSeverity(e.target.value)}
          aria-label="Filter by severity"
          className="px-3 py-2 rounded-lg bg-sentinel-surface border border-sentinel-border text-sm text-sentinel-text-secondary outline-none cursor-pointer"
        >
          <option value="">All Severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>

        <select
          value={filterStatus}
          onChange={(e) => setFilterStatus(e.target.value)}
          aria-label="Filter by status"
          className="px-3 py-2 rounded-lg bg-sentinel-surface border border-sentinel-border text-sm text-sentinel-text-secondary outline-none cursor-pointer"
        >
          <option value="">All Statuses</option>
          <option value="detected">Detected</option>
          <option value="investigating">Investigating</option>
          <option value="mitigating">Mitigating</option>
          <option value="resolved">Resolved</option>
        </select>
      </div>

      {/* Incidents Table */}
      <div className="bg-sentinel-surface border border-sentinel-border rounded-xl overflow-hidden">
        <div className="grid grid-cols-[1fr_110px_120px_140px_90px_32px] gap-4 px-5 py-3 border-b border-sentinel-border text-xs font-medium text-sentinel-text-muted uppercase tracking-wider">
          <span>Incident</span>
          <span>Severity</span>
          <span>Status</span>
          <span>Service</span>
          <span>Time</span>
          <span />
        </div>

        <div className="divide-y divide-sentinel-border">
          {loading ? (
            <div className="px-5 py-12 text-center text-sentinel-text-muted text-sm">
              <div className="animate-shimmer h-4 w-48 mx-auto rounded" />
            </div>
          ) : filtered.length === 0 ? (
            <div className="px-5 py-12 text-center text-sentinel-text-muted text-sm">
              No incidents match your filters
            </div>
          ) : (
            filtered.map((inc) => (
              <Link
                key={inc.id}
                href={`/incidents/${inc.id}`}
                className="grid grid-cols-[1fr_110px_120px_140px_90px_32px] gap-4 px-5 py-3.5 items-center hover:bg-sentinel-hover/40 transition-colors group"
              >
                <div className="min-w-0">
                  <p className="text-sm font-medium text-sentinel-text truncate group-hover:text-sentinel-primary transition-colors">
                    {inc.title}
                  </p>
                  <p className="text-xs text-sentinel-text-muted truncate mt-0.5">
                    {inc.description}
                  </p>
                </div>

                <span
                  className={cn(
                    "text-[11px] font-medium px-2.5 py-1 rounded-full border w-fit",
                    SEVERITY_BG[inc.severity],
                  )}
                >
                  {capitalise(inc.severity)}
                </span>

                <div className="flex items-center gap-2">
                  <span
                    className={cn(
                      "w-2 h-2 rounded-full shrink-0",
                      STATUS_COLORS[inc.status],
                      inc.status !== "resolved" && "animate-pulse-dot",
                    )}
                  />
                  <span className="text-xs text-sentinel-text-secondary">
                    {capitalise(inc.status)}
                  </span>
                </div>

                <span className="text-xs text-sentinel-text-secondary font-mono truncate">
                  {inc.service || "—"}
                </span>

                <span className="text-xs text-sentinel-text-muted">
                  {timeAgo(inc.created_at)}
                </span>

                <ChevronRight className="w-4 h-4 text-sentinel-text-muted group-hover:text-sentinel-primary transition-colors" />
              </Link>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

export default function IncidentsPage() {
  return (
    <Suspense
      fallback={
        <div className="max-w-[1200px] mx-auto py-12">
          <div className="animate-shimmer h-8 w-48 rounded" />
        </div>
      }
    >
      <IncidentsListInner />
    </Suspense>
  );
}
