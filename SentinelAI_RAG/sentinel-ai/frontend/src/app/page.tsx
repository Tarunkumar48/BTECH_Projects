"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Activity,
  Server,
  ArrowUpRight,
  ArrowDownRight,
  ShieldAlert,
  ChevronRight,
  Zap,
  TrendingUp,
  Flame,
} from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { cn, timeAgo, capitalise } from "@/lib/utils";
import { SEVERITY_BG, STATUS_COLORS, SERVICES } from "@/lib/constants";
import {
  getIncidents,
  getHealthSummary,
  getMetricsTimeseries,
  simulateAnomaly,
} from "@/lib/api";
import { useWS } from "@/components/providers/WebSocketProvider";
import type { Incident, HealthSummary, TimeseriesPoint } from "@/types";

/* ================================================================
   Fallback data (shown only if backend is unreachable)
   ================================================================ */
const DEMO_INCIDENTS: Incident[] = [
  {
    id: "d1",
    title: "High CPU on api-gateway",
    description: "CPU utilisation at 94% for 8 minutes",
    severity: "critical",
    status: "investigating",
    source: "anomaly_detector",
    root_cause: "",
    remediation: "",
    service: "api-gateway",
    created_at: new Date(0).toISOString(),
    updated_at: new Date(0).toISOString(),
    resolved_at: "",
  },
];

const DEMO_HEALTH: HealthSummary = {
  total_incidents: 0,
  by_severity: { critical: 0, high: 0, medium: 0, low: 0 },
  by_status: { detected: 0, investigating: 0, mitigating: 0, resolved: 0 },
  services: SERVICES.map((name) => ({
    name,
    status: "healthy" as const,
    incident_count: 0,
  })),
};

function buildFallbackChart(now: number): TimeseriesPoint[] {
  return Array.from({ length: 12 }, (_, i) => ({
    time: new Date(now - (11 - i) * 3600_000).toLocaleTimeString("en", {
      hour: "2-digit",
      minute: "2-digit",
    }),
    latency: Math.round(115 + (i > 8 ? i * 14 : (i % 3) * 18)),
    errors: Number((0.4 + (i > 9 ? 1.8 : 0.2)).toFixed(2)),
  }));
}

/* ================================================================
   Stat Card
   ================================================================ */
function StatCard({
  label,
  value,
  icon: Icon,
  change,
  accent,
}: {
  label: string;
  value: string | number;
  icon: React.ElementType;
  change?: { value: string; positive: boolean };
  accent: string;
}) {
  return (
    <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 flex flex-col gap-3 hover:border-sentinel-border-active/40 transition-colors animate-slide-up">
      <div className="flex items-center justify-between">
        <span className="text-sm text-sentinel-text-secondary">{label}</span>
        <div className={cn("p-2 rounded-lg", accent)}>
          <Icon className="w-4 h-4" />
        </div>
      </div>
      <div className="flex items-end gap-2">
        <span className="text-3xl font-bold text-sentinel-text">{value}</span>
        {change && (
          <span
            className={cn(
              "flex items-center gap-0.5 text-xs font-medium mb-1",
              change.positive ? "text-sentinel-mint" : "text-sentinel-coral",
            )}
          >
            {change.positive ? (
              <ArrowDownRight className="w-3 h-3" />
            ) : (
              <ArrowUpRight className="w-3 h-3" />
            )}
            {change.value}
          </span>
        )}
      </div>
    </div>
  );
}

/* ================================================================
   Service Health Dot
   ================================================================ */
function ServiceDot({
  service,
}: {
  service: { name: string; status: string; incident_count: number };
}) {
  const color: Record<string, string> = {
    healthy: "bg-sentinel-mint",
    degraded: "bg-sentinel-amber",
    critical: "bg-sentinel-coral",
    unknown: "bg-sentinel-text-muted",
  };
  return (
    <div className="bg-sentinel-elevated border border-sentinel-border rounded-lg p-4 flex items-center gap-3 hover:border-sentinel-border-active/30 transition-colors">
      <span
        className={cn(
          "w-3 h-3 rounded-full shrink-0",
          color[service.status] ?? color.unknown,
          service.status !== "healthy" && "animate-pulse-dot",
        )}
      />
      <div className="min-w-0">
        <p className="text-sm font-medium text-sentinel-text truncate">
          {service.name}
        </p>
        <p className="text-xs text-sentinel-text-muted">
          {capitalise(service.status)}
          {service.incident_count > 0 &&
            ` · ${service.incident_count} active`}
        </p>
      </div>
    </div>
  );
}

/* ================================================================
   Dashboard Page
   ================================================================ */
export default function DashboardPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [health, setHealth] = useState<HealthSummary>(DEMO_HEALTH);
  const [chartData, setChartData] = useState<TimeseriesPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [simPattern, setSimPattern] = useState<
    "cpu_spike" | "db_exhaustion" | "latency_spike" | "memory_leak"
  >("cpu_spike");
  const [simService, setSimService] = useState<string>("api-gateway");
  const [simulating, setSimulating] = useState(false);

  const { lastEvent } = useWS();

  const fetchData = useCallback(async () => {
    try {
      const [inc, hp, ts] = await Promise.all([
        getIncidents(),
        getHealthSummary(),
        getMetricsTimeseries({ limit: 24 }),
      ]);
      setIncidents(inc);
      setHealth(hp);
      setChartData(ts.length > 0 ? ts : buildFallbackChart(Date.now()));
    } catch {
      setIncidents((prev) => (prev.length > 0 ? prev : DEMO_INCIDENTS));
      setChartData((prev) =>
        prev.length > 0 ? prev : buildFallbackChart(Date.now()),
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  /* Auto-refresh dashboard live whenever any WebSocket event arrives */
  useEffect(() => {
    if (lastEvent) {
      fetchData();
    }
  }, [lastEvent, fetchData]);

  const handleSimulate = async () => {
    setSimulating(true);
    try {
      await simulateAnomaly({ service: simService, pattern: simPattern });
      await fetchData();
    } catch {
      /* handled silently */
    } finally {
      setSimulating(false);
    }
  };

  const active = incidents.filter((i) => i.status !== "resolved").length;
  const critical = incidents.filter(
    (i) => i.severity === "critical" && i.status !== "resolved",
  ).length;

  return (
    <div className="space-y-6 max-w-[1400px] mx-auto">
      {/* ---- Live Fault Injection Bar (ML Anomaly Simulator) ---- */}
      <div className="bg-sentinel-surface border border-sentinel-border rounded-xl px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-sentinel-coral/15 text-sentinel-coral">
            <Flame className="w-4 h-4" />
          </div>
          <div>
            <p className="text-sm font-semibold text-sentinel-text">
              Live Anomaly Simulator
            </p>
            <p className="text-xs text-sentinel-text-muted">
              Inject anomalous logs → Isolation Forest detects → Auto-creates incident via WebSocket
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={simService}
            onChange={(e) => setSimService(e.target.value)}
            aria-label="Target service"
            className="px-3 py-1.5 rounded-lg bg-sentinel-elevated border border-sentinel-border text-xs text-sentinel-text-secondary outline-none"
          >
            {SERVICES.map((svc) => (
              <option key={svc} value={svc}>
                {svc}
              </option>
            ))}
          </select>

          <select
            value={simPattern}
            onChange={(e) =>
              setSimPattern(
                e.target.value as
                  | "cpu_spike"
                  | "db_exhaustion"
                  | "latency_spike"
                  | "memory_leak",
              )
            }
            aria-label="Anomaly pattern"
            className="px-3 py-1.5 rounded-lg bg-sentinel-elevated border border-sentinel-border text-xs text-sentinel-text-secondary outline-none"
          >
            <option value="cpu_spike">CPU Saturation</option>
            <option value="db_exhaustion">DB Pool Exhaustion</option>
            <option value="latency_spike">P99 Latency Spike</option>
            <option value="memory_leak">Memory Leak / OOM</option>
          </select>

          <button
            onClick={handleSimulate}
            disabled={simulating}
            className={cn(
              "flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all",
              simulating
                ? "bg-sentinel-elevated text-sentinel-text-muted cursor-not-allowed"
                : "bg-sentinel-primary hover:bg-sentinel-primary-hover text-white cursor-pointer",
            )}
          >
            <Zap className={cn("w-3.5 h-3.5", simulating && "animate-spin")} />
            {simulating ? "Injecting…" : "Simulate Anomaly"}
          </button>
        </div>
      </div>

      {/* ---- Stat Cards ---- */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total Incidents"
          value={health.total_incidents}
          icon={AlertTriangle}
          accent="bg-sentinel-primary/15 text-sentinel-primary"
        />
        <StatCard
          label="Critical Active"
          value={critical}
          icon={ShieldAlert}
          change={
            critical > 0
              ? { value: `${critical} open`, positive: false }
              : undefined
          }
          accent="bg-sentinel-coral/15 text-sentinel-coral"
        />
        <StatCard
          label="Active Incidents"
          value={active}
          icon={Activity}
          accent="bg-sentinel-amber/15 text-sentinel-amber"
        />
        <StatCard
          label="Services Monitored"
          value={health.services?.length ?? 5}
          icon={Server}
          accent="bg-sentinel-cyan/15 text-sentinel-cyan"
        />
      </div>

      {/* ---- Main Grid ---- */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Incident Feed (2 cols) */}
        <div className="lg:col-span-2 bg-sentinel-surface border border-sentinel-border rounded-xl animate-slide-up">
          <div className="flex items-center justify-between px-5 py-4 border-b border-sentinel-border">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Zap className="w-4 h-4 text-sentinel-primary" />
              Recent Incidents
            </h2>
            <Link
              href="/incidents"
              className="text-xs text-sentinel-primary hover:text-sentinel-primary-hover flex items-center gap-1"
            >
              View all <ChevronRight className="w-3 h-3" />
            </Link>
          </div>
          <div className="divide-y divide-sentinel-border">
            {loading ? (
              <div className="p-5 space-y-3">
                {Array.from({ length: 4 }).map((_, i) => (
                  <div
                    key={i}
                    className="h-10 rounded-lg bg-sentinel-elevated animate-shimmer"
                  />
                ))}
              </div>
            ) : (
              incidents.slice(0, 5).map((inc) => (
                <Link
                  key={inc.id}
                  href={`/incidents/${inc.id}`}
                  className="flex items-center gap-4 px-5 py-3.5 hover:bg-sentinel-hover/50 transition-colors group"
                >
                  <span
                    className={cn(
                      "w-2 h-2 rounded-full shrink-0",
                      STATUS_COLORS[inc.status],
                      inc.status !== "resolved" && "animate-pulse-dot",
                    )}
                  />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-sentinel-text truncate group-hover:text-sentinel-primary transition-colors">
                      {inc.title}
                    </p>
                    <p className="text-xs text-sentinel-text-muted truncate">
                      {inc.service} · {timeAgo(inc.created_at)}
                    </p>
                  </div>
                  <span
                    className={cn(
                      "text-[11px] font-medium px-2 py-0.5 rounded-full border shrink-0",
                      SEVERITY_BG[inc.severity],
                    )}
                  >
                    {inc.severity}
                  </span>
                </Link>
              ))
            )}
            {!loading && incidents.length === 0 && (
              <p className="text-sm text-sentinel-text-muted text-center py-8">
                No incidents — systems healthy
              </p>
            )}
          </div>
        </div>

        {/* System Health (1 col) */}
        <div className="bg-sentinel-surface border border-sentinel-border rounded-xl animate-slide-up">
          <div className="px-5 py-4 border-b border-sentinel-border">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Server className="w-4 h-4 text-sentinel-cyan" />
              System Health
            </h2>
          </div>
          <div className="p-4 space-y-3">
            {(health.services ?? []).map((svc) => (
              <ServiceDot key={svc.name} service={svc} />
            ))}
          </div>
        </div>
      </div>

      {/* ---- Metrics Chart ---- */}
      <div className="bg-sentinel-surface border border-sentinel-border rounded-xl animate-slide-up">
        <div className="px-5 py-4 border-b border-sentinel-border flex items-center justify-between">
          <h2 className="text-base font-semibold flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-sentinel-mint" />
            Latency &amp; Error Rate — Live Telemetry
          </h2>
          <span className="text-xs text-sentinel-text-muted">
            {chartData.length} buckets
          </span>
        </div>
        <div className="p-4 h-[280px]">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={chartData}
              margin={{ top: 5, right: 20, bottom: 0, left: 0 }}
            >
              <defs>
                <linearGradient id="gLatency" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="gErrors" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#EF4444" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#2A2A42" />
              <XAxis
                dataKey="time"
                tick={{ fill: "#6B7280", fontSize: 11 }}
                axisLine={{ stroke: "#2A2A42" }}
                tickLine={false}
              />
              <YAxis
                tick={{ fill: "#6B7280", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1C1C2E",
                  border: "1px solid #2A2A42",
                  borderRadius: "8px",
                  color: "#F1F0F5",
                  fontSize: "12px",
                }}
              />
              <Area
                type="monotone"
                dataKey="latency"
                name="Latency (ms)"
                stroke="#8B5CF6"
                fillOpacity={1}
                fill="url(#gLatency)"
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="errors"
                name="Error Rate (%)"
                stroke="#EF4444"
                fillOpacity={1}
                fill="url(#gErrors)"
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
