"use client";

import { useEffect, useState } from "react";
import { Settings, Info, CheckCircle2, AlertTriangle, RefreshCw } from "lucide-react";
import { API_BASE } from "@/lib/constants";
import { useWS } from "@/components/providers/WebSocketProvider";
import { cn } from "@/lib/utils";

interface RagStatus {
  gemini_configured: boolean;
  llm_mode: string;
  embedding_mode: string;
  vector_backend: string;
  indexed_chunks: number;
}

export default function SettingsPage() {
  const { connected } = useWS();
  const [backendUp, setBackendUp] = useState<boolean | null>(null);
  const [ragStatus, setRagStatus] = useState<RagStatus | null>(null);
  const [checking, setChecking] = useState(false);

  const checkConnections = async () => {
    setChecking(true);
    try {
      const [hRes, rRes] = await Promise.all([
        fetch(`${API_BASE}/healthz`),
        fetch(`${API_BASE}/api/rag/status`),
      ]);
      setBackendUp(hRes.ok);
      if (rRes.ok) {
        setRagStatus(await rRes.json());
      }
    } catch {
      setBackendUp(false);
      setRagStatus(null);
    } finally {
      setChecking(false);
    }
  };

  useEffect(() => {
    checkConnections();
  }, []);

  return (
    <div className="max-w-[820px] mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-sentinel-text">Settings</h1>
        <button
          onClick={checkConnections}
          disabled={checking}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-sentinel-elevated hover:bg-sentinel-hover border border-sentinel-border text-xs text-sentinel-text-secondary cursor-pointer"
        >
          <RefreshCw className={cn("w-3.5 h-3.5", checking && "animate-spin")} />
          Re-check Connections
        </button>
      </div>

      {/* Live Connectivity & RAG Mode */}
      <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-6 space-y-4 animate-slide-up">
        <h2 className="text-base font-semibold flex items-center gap-2">
          <Settings className="w-4 h-4 text-sentinel-primary" />
          Live API &amp; RAG Connectivity
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
          <div className="p-3.5 rounded-lg bg-sentinel-elevated border border-sentinel-border flex items-center justify-between">
            <span className="text-sentinel-text-secondary">FastAPI Backend</span>
            <span
              className={cn(
                "flex items-center gap-1.5 text-xs font-medium",
                backendUp ? "text-sentinel-mint" : "text-sentinel-coral",
              )}
            >
              {backendUp ? (
                <>
                  <CheckCircle2 className="w-3.5 h-3.5" /> Connected
                </>
              ) : (
                <>
                  <AlertTriangle className="w-3.5 h-3.5" /> Unreachable
                </>
              )}
            </span>
          </div>

          <div className="p-3.5 rounded-lg bg-sentinel-elevated border border-sentinel-border flex items-center justify-between">
            <span className="text-sentinel-text-secondary">WebSocket Stream</span>
            <span
              className={cn(
                "flex items-center gap-1.5 text-xs font-medium",
                connected ? "text-sentinel-mint" : "text-sentinel-coral",
              )}
            >
              {connected ? "Connected" : "Disconnected"}
            </span>
          </div>

          <div className="p-3.5 rounded-lg bg-sentinel-elevated border border-sentinel-border flex items-center justify-between">
            <span className="text-sentinel-text-secondary">LLM Mode</span>
            <span className="text-xs font-mono text-sentinel-cyan">
              {ragStatus?.llm_mode ?? "Unknown"}
            </span>
          </div>

          <div className="p-3.5 rounded-lg bg-sentinel-elevated border border-sentinel-border flex items-center justify-between">
            <span className="text-sentinel-text-secondary">Indexed Runbook Chunks</span>
            <span className="text-xs font-mono text-sentinel-primary">
              {ragStatus?.indexed_chunks ?? 0} chunks ({ragStatus?.vector_backend ?? "—"})
            </span>
          </div>
        </div>

        <div className="space-y-3 pt-2">
          <div>
            <label className="text-sm text-sentinel-text-secondary block mb-1">
              Backend API URL
            </label>
            <input
              type="text"
              value={API_BASE}
              readOnly
              className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text-muted font-mono"
            />
          </div>
          <div>
            <label className="text-sm text-sentinel-text-secondary block mb-1">
              Gemini API Key Status
            </label>
            <input
              type="text"
              value={
                ragStatus?.gemini_configured
                  ? "Configured (Live Gemini API active)"
                  : "Not set — running in Offline TF-IDF & Runbook Fallback Mode"
              }
              readOnly
              className="w-full px-3 py-2 rounded-lg bg-sentinel-elevated border border-sentinel-border text-sm text-sentinel-text-muted"
            />
            <p className="text-xs text-sentinel-text-muted mt-1">
              To enable live Gemini LLM synthesis, set{" "}
              <code className="text-sentinel-cyan">GEMINI_API_KEY</code> in{" "}
              <code className="text-sentinel-cyan">backend/.env</code> and restart the backend.
            </p>
          </div>
        </div>
      </div>

      {/* About */}
      <div className="bg-sentinel-surface border border-sentinel-border rounded-xl p-6 animate-slide-up">
        <h2 className="text-base font-semibold flex items-center gap-2 mb-3">
          <Info className="w-4 h-4 text-sentinel-cyan" />
          About SentinelAI
        </h2>
        <div className="text-sm text-sentinel-text-secondary space-y-2">
          <p>
            <strong className="text-sentinel-text">Version:</strong> 1.0.0
          </p>
          <p>
            <strong className="text-sentinel-text">Stack:</strong> Next.js 16 · FastAPI · SQLite · Vector Store · Gemini
          </p>
          <p>
            <strong className="text-sentinel-text">ML:</strong> Isolation Forest anomaly detection (scikit-learn)
          </p>
          <p>
            <strong className="text-sentinel-text">RAG:</strong> Document chunking → Embedding → Retrieval → Reranking → Gemini / Fallback synthesis
          </p>
        </div>
      </div>
    </div>
  );
}
