/** Severity → Tailwind colour class map. */
export const SEVERITY_COLORS: Record<string, string> = {
  critical: "text-sentinel-coral",
  high: "text-sentinel-amber",
  medium: "text-sentinel-cyan",
  low: "text-sentinel-text-secondary",
} as const;

export const SEVERITY_BG: Record<string, string> = {
  critical: "bg-sentinel-coral/15 text-sentinel-coral border-sentinel-coral/30",
  high: "bg-sentinel-amber/15 text-sentinel-amber border-sentinel-amber/30",
  medium: "bg-sentinel-cyan/15 text-sentinel-cyan border-sentinel-cyan/30",
  low: "bg-sentinel-elevated text-sentinel-text-secondary border-sentinel-border",
} as const;

export const STATUS_COLORS: Record<string, string> = {
  detected: "bg-sentinel-coral",
  investigating: "bg-sentinel-amber",
  mitigating: "bg-sentinel-cyan",
  resolved: "bg-sentinel-mint",
} as const;

export const STATUS_BG: Record<string, string> = {
  detected: "bg-sentinel-coral/15 text-sentinel-coral border-sentinel-coral/30",
  investigating:
    "bg-sentinel-amber/15 text-sentinel-amber border-sentinel-amber/30",
  mitigating: "bg-sentinel-cyan/15 text-sentinel-cyan border-sentinel-cyan/30",
  resolved: "bg-sentinel-mint/15 text-sentinel-mint border-sentinel-mint/30",
} as const;

export const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";

export const SERVICES = [
  "api-gateway",
  "auth-service",
  "payment-service",
  "user-service",
  "notification-service",
] as const;

export const NAV_ITEMS = [
  { label: "Dashboard", href: "/", icon: "LayoutDashboard" },
  { label: "Incidents", href: "/incidents", icon: "AlertTriangle" },
  { label: "Runbooks", href: "/runbooks", icon: "BookOpen" },
  { label: "Analytics", href: "/analytics", icon: "BarChart3" },
  { label: "Settings", href: "/settings", icon: "Settings" },
] as const;
