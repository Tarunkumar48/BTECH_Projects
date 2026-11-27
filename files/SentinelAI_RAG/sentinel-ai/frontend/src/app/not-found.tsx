"use client";

import Link from "next/link";
import { ShieldAlert, ArrowLeft } from "lucide-react";

export default function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] px-4 text-center">
      <div className="w-14 h-14 rounded-2xl bg-sentinel-amber/15 border border-sentinel-amber/30 flex items-center justify-center mb-4">
        <ShieldAlert className="w-7 h-7 text-sentinel-amber" />
      </div>
      <h1 className="text-2xl font-bold text-sentinel-text mb-2">
        Resource Not Found
      </h1>
      <p className="text-sm text-sentinel-text-secondary max-w-md mb-6">
        The requested incident, runbook, or telemetry view does not exist or has been archived.
      </p>
      <Link
        href="/"
        className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-sentinel-primary hover:bg-sentinel-primary-hover text-white text-sm font-medium transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> Back to Command Center
      </Link>
    </div>
  );
}
