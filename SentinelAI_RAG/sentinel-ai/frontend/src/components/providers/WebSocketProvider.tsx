"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
  useRef,
} from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Sparkles,
  Wrench,
  Activity,
  X,
  CheckCircle2,
} from "lucide-react";
import { useWebSocket } from "@/hooks/useWebSocket";
import { cn, timeAgo } from "@/lib/utils";
import type { WSEvent } from "@/types";

export interface ToastItem {
  id: string;
  type: WSEvent["type"];
  title: string;
  message: string;
  severity?: string;
  incidentId?: string;
  createdAt: string;
}

interface WebSocketContextValue {
  connected: boolean;
  lastEvent: WSEvent | null;
  notifications: ToastItem[];
  unreadCount: number;
  soundEnabled: boolean;
  toggleSound: () => void;
  markAllRead: () => void;
  clearNotifications: () => void;
}

const WebSocketContext = createContext<WebSocketContextValue>({
  connected: false,
  lastEvent: null,
  notifications: [],
  unreadCount: 0,
  soundEnabled: true,
  toggleSound: () => {},
  markAllRead: () => {},
  clearNotifications: () => {},
});

export function useWS() {
  return useContext(WebSocketContext);
}

/** Play a subtle dual-tone alert chime using Web Audio API for critical events. */
function playAlertTone() {
  if (typeof window === "undefined") return;
  try {
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext?: typeof AudioContext })
        .webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(587.33, ctx.currentTime); // D5
    osc.frequency.setValueAtTime(880, ctx.currentTime + 0.12); // A5
    gain.gain.setValueAtTime(0.06, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.35);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.36);
  } catch {
    /* audio blocked by browser autoplay policy — safely ignore */
  }
}

function buildToastFromEvent(evt: WSEvent): ToastItem {
  const data = evt.data ?? {};
  const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const now = new Date().toISOString();

  switch (evt.type) {
    case "anomaly_detected": {
      const inc = (data.incident as Record<string, unknown>) ?? {};
      return {
        id,
        type: evt.type,
        title: "ML Anomaly Detected",
        message: String(
          inc.title || `Anomalous telemetry flagged on ${data.service || "service"}`,
        ),
        severity: String(inc.severity || "critical"),
        incidentId: inc.id ? String(inc.id) : undefined,
        createdAt: now,
      };
    }
    case "incident_created":
      return {
        id,
        type: evt.type,
        title: "New Incident Created",
        message: String(data.title || "An incident was created"),
        severity: String(data.severity || "high"),
        incidentId: data.id ? String(data.id) : undefined,
        createdAt: now,
      };
    case "incident_updated":
      return {
        id,
        type: evt.type,
        title: "Incident Updated",
        message: `${String(data.title || "Incident")} → ${String(data.status || "updated")}`,
        severity: String(data.severity || "medium"),
        incidentId: data.id ? String(data.id) : undefined,
        createdAt: now,
      };
    case "diagnosis_complete":
      return {
        id,
        type: evt.type,
        title: "AI Diagnosis Complete",
        message: "RAG root-cause analysis and remediation steps are ready.",
        severity: "medium",
        incidentId: data.incident_id ? String(data.incident_id) : undefined,
        createdAt: now,
      };
    case "remediation_executed":
      return {
        id,
        type: evt.type,
        title: "Remediation Executed",
        message: `Action applied: ${String(data.action || "mitigation")}`,
        severity: "low",
        incidentId: data.incident_id ? String(data.incident_id) : undefined,
        createdAt: now,
      };
  }
}

export function WebSocketProvider({ children }: { children: React.ReactNode }) {
  const { connected, lastEvent } = useWebSocket();
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const [notifications, setNotifications] = useState<ToastItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const soundRef = useRef(soundEnabled);
  soundRef.current = soundEnabled;

  useEffect(() => {
    if (!lastEvent) return;
    const item = buildToastFromEvent(lastEvent);

    setNotifications((prev) => [item, ...prev].slice(0, 20));
    setUnreadCount((c) => c + 1);
    setToasts((prev) => [item, ...prev].slice(0, 4));

    if (
      soundRef.current &&
      (item.severity === "critical" || lastEvent.type === "anomaly_detected")
    ) {
      playAlertTone();
    }

    const timer = setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== item.id));
    }, 6000);

    return () => clearTimeout(timer);
  }, [lastEvent]);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const toggleSound = useCallback(() => setSoundEnabled((s) => !s), []);
  const markAllRead = useCallback(() => setUnreadCount(0), []);
  const clearNotifications = useCallback(() => {
    setNotifications([]);
    setUnreadCount(0);
  }, []);

  return (
    <WebSocketContext.Provider
      value={{
        connected,
        lastEvent,
        notifications,
        unreadCount,
        soundEnabled,
        toggleSound,
        markAllRead,
        clearNotifications,
      }}
    >
      {children}

      {/* ---- Live Toast Stack ---- */}
      <div
        aria-live="polite"
        className="fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 w-88 max-w-[calc(100vw-2rem)] pointer-events-none"
      >
        {toasts.map((toast) => {
          const isCritical =
            toast.severity === "critical" || toast.type === "anomaly_detected";
          const Icon =
            toast.type === "diagnosis_complete"
              ? Sparkles
              : toast.type === "remediation_executed"
                ? Wrench
                : toast.type === "incident_updated"
                  ? CheckCircle2
                  : toast.type === "anomaly_detected"
                    ? Activity
                    : AlertTriangle;

          return (
            <div
              key={toast.id}
              className={cn(
                "pointer-events-auto rounded-xl p-4 bg-sentinel-elevated border shadow-2xl animate-slide-in-right flex items-start gap-3",
                isCritical
                  ? "border-sentinel-coral/70 shadow-sentinel-coral/20"
                  : "border-sentinel-border-active/50",
              )}
            >
              <div
                className={cn(
                  "p-2 rounded-lg shrink-0",
                  isCritical
                    ? "bg-sentinel-coral/20 text-sentinel-coral animate-pulse-dot"
                    : "bg-sentinel-primary/20 text-sentinel-primary",
                )}
              >
                <Icon className="w-4 h-4" />
              </div>

              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-semibold text-sentinel-text">
                    {toast.title}
                  </p>
                  <span className="text-[10px] text-sentinel-text-muted">
                    {timeAgo(toast.createdAt)}
                  </span>
                </div>
                <p className="text-xs text-sentinel-text-secondary mt-0.5 line-clamp-2">
                  {toast.message}
                </p>
                {toast.incidentId && (
                  <Link
                    href={`/incidents/${toast.incidentId}`}
                    onClick={() => dismissToast(toast.id)}
                    className="inline-block text-[11px] font-medium text-sentinel-primary hover:text-sentinel-primary-hover mt-1.5"
                  >
                    Inspect incident →
                  </Link>
                )}
              </div>

              <button
                onClick={() => dismissToast(toast.id)}
                className="text-sentinel-text-muted hover:text-sentinel-text shrink-0"
                aria-label="Dismiss notification"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          );
        })}
      </div>
    </WebSocketContext.Provider>
  );
}
