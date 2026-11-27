"use client";

export const dynamic = "force-dynamic";

import { useEffect, useState, useCallback } from "react";
import {
  BarChart3,
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  Clock,
  CheckCircle2,
  PieChart,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart as RPieChart,
  Pie,
  Cell,
} from "recharts";
import { cn, capitalise } from "@/lib/utils";
import { getIncidents, getHealthSummary } from "@/lib/api";
import type { Incident, HealthSummary } from "@/types";

const SEVERITY_CHART_COLORS = {
  critical: "#EF4444",
  high: "#FFB627",
  medium: "#22D3EE",
  low: "#6B7280",
};

const STATUS_CHART_COLORS = {
  detected: "#EF4444",
  investigating: "#FFB627",
  mitigating: "#22D3EE",
  resolved: "#06D6A0",
};

export default function AnalyticsPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [health, setHealth] = useState<HealthSummary | null>(null);

  const fetchData = useCallback(async () => {
    try {
      const [inc, hp] = await Promise.all([getIncidents(), getHealthSummary()]);
      setIncidents(inc);
      setHealth(hp);
    } catch {
      /* use empty */
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  /* Compute analytics */
  const severityData = Object.entries(health?.by_severity ?? {}).map(
    ([name, value]) => ({
      name: capitalise(name),
      value: value as number,
      fill: SEVERITY_CHART_COLORS[name as keyof typeof SEVERITY_CHART_COLORS] ?? "#6B7280",
    }),
  );

  const statusData = Object.entries(health?.by_status ?? {}).map(
    ([name, value]) => ({
      name: capitalise(name),
      value: value as number,
      fill: STATUS_CHART_COLORS[name as keyof typeof STATUS_CHART_COLORS] ?? "#6B7280",
    }),
  );

  const resolved = incidents.filter((i) => i.status === "resolved");
  const avgMttr =
    resolved.length > 0
      ? Math.round(
          resolved.reduce((sum, i) => {
            const start = new Date(i.created_at).getTime();
            const end = new Date(i.resolved_at || i.updated_at).getTime();
            return sum + (end - start) / 60_000;
          }, 0) / resolved.length,
        )
      : 0;

  /* Service incident counts for bar chart */
  const serviceMap = new Map<string, number>();
  incidents.forEach((i) => {
    if (i.service) serviceMap.set(i.service, (serviceMap.get(i.service) ?? 0) + 1);
  });
  const serviceData = [...serviceMap.entries()]
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count);

  return (
    <div className="max-w-[1200px] mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-sentinel-text">Analytics</h1>

      {/* Summary cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
          <p className="text-sm text-sentinel-text-secondary mb-1">
            Total Incidents
          </p>
          <p className="text-3xl font-bold">{health?.total_incidents ?? 0}</p>
        </div>
        <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
          <p className="text-sm text-sentinel-text-secondary mb-1">
            Avg MTTR
          </p>
          <p className="text-3xl font-bold flex items-center gap-2">
            <Clock className="w-6 h-6 text-sentinel-cyan" />
            {avgMttr > 0 ? `${avgMttr}m` : "—"}
          </p>
        </div>
        <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
          <p className="text-sm text-sentinel-text-secondary mb-1">
            Resolution Rate
          </p>
          <p className="text-3xl font-bold flex items-center gap-2">
            <CheckCircle2 className="w-6 h-6 text-sentinel-mint" />
            {incidents.length > 0
              ? `${Math.round((resolved.length / incidents.length) * 100)}%`
              : "—"}
          </p>
        </div>
      </div>

      {/* Charts grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Severity pie */}
        <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
          <h2 className="text-base font-semibold mb-4">By Severity</h2>
          <div className="h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <RPieChart>
                <Pie
                  data={severityData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={3}
                  dataKey="value"
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {severityData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1C1C2E",
                    border: "1px solid #2A2A42",
                    borderRadius: "8px",
                    color: "#F1F0F5",
                    fontSize: "12px",
                  }}
                />
              </RPieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Status pie */}
        <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
          <h2 className="text-base font-semibold mb-4">By Status</h2>
          <div className="h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <RPieChart>
                <Pie
                  data={statusData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={3}
                  dataKey="value"
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {statusData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1C1C2E",
                    border: "1px solid #2A2A42",
                    borderRadius: "8px",
                    color: "#F1F0F5",
                    fontSize: "12px",
                  }}
                />
              </RPieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Incidents by service (bar chart) */}
        <div className="lg:col-span-2 bg-sentinel-surface border border-sentinel-border rounded-xl p-5 animate-slide-up">
          <h2 className="text-base font-semibold mb-4">Incidents by Service</h2>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={serviceData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2A2A42" />
                <XAxis
                  dataKey="name"
                  tick={{ fill: "#6B7280", fontSize: 11 }}
                  axisLine={{ stroke: "#2A2A42" }}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fill: "#6B7280", fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                  allowDecimals={false}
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
                <Bar dataKey="count" fill="#8B5CF6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
