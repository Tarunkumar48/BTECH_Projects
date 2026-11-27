"use client";

import { useEffect } from "react";
import { AlertOctagon, RefreshCw } from "lucide-react";

export default function ErrorBoundary({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log exception to local telemetry console
    console.error("SentinelAI Application Exception Caught by ErrorBoundary:", error);
  }, [error]);

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] px-4 text-center">
      <div className="w-14 h-14 rounded-2xl bg-sentinel-coral/15 border border-sentinel-coral/30 flex items-center justify-center mb-4">
        <AlertOctagon className="w-7 h-7 text-sentinel-coral" />
      </div>
      <h2 className="text-xl font-bold text-sentinel-text mb-2">
        Command Center Protected
      </h2>
      <p className="text-sm text-sentinel-text-secondary max-w-md mb-6 leading-relaxed">
        An unexpected error occurred in this view. SentinelAI intercepted the failure to prevent application breakdown.
      </p>
      <button
        onClick={() => reset()}
        className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-sentinel-primary hover:bg-sentinel-primary-hover text-white text-sm font-medium transition-colors"
      >
        <RefreshCw className="w-4 h-4" /> Reload Component
      </button>
    </div>
  );
}
