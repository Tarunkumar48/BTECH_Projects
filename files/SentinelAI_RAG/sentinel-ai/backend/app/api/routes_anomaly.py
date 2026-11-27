from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import aiosqlite
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.db.database import execute, get_db
from app.ml.anomaly_detector import score_logs
from app.models.incident import IncidentCreate
from app.services import anomaly_service, incident_service

router = APIRouter(prefix="/api/anomaly", tags=["anomaly"])

_SIMULATION_TEMPLATES: dict[str, dict] = {
    "cpu_spike": {
        "title": "ML Anomaly: CPU saturation & timeout burst on {service}",
        "severity": "critical",
        "metric_name": "cpu_usage_percent",
        "metric_value": 96.4,
        "latency_ms": 2850.0,
        "error_rate": 28.0,
        "logs": [
            "ERROR [{service}] CPU throttling detected on worker pool, request failed in 2840ms",
            "ERROR [{service}] Event loop blocked 3120ms during regex validation in 3120ms",
            "CRITICAL [{service}] Health check timeout after 5000ms (CPU 96.4%)",
            "ERROR [{service}] Upstream gateway aborted request in 2650ms",
            "WARN [{service}] Auto-scaler at max replicas; queue depth rising latency=1950ms",
        ],
    },
    "db_exhaustion": {
        "title": "ML Anomaly: Database connection pool exhausted on {service}",
        "severity": "critical",
        "metric_name": "active_connections",
        "metric_value": 845.0,
        "latency_ms": 3420.0,
        "error_rate": 34.0,
        "logs": [
            "CRITICAL [{service}] OperationalError: too many connections; pool exhausted in 3420ms",
            "ERROR [{service}] ConnectionRefusedError acquiring DB handle after 3010ms",
            "ERROR [{service}] Transaction rolled back: pool timeout latency=3890ms",
            "CRITICAL [{service}] Database primary pg_stat_activity hit max_connections in 2910ms",
            "WARN [{service}] Waiting queries exceed threshold (48 queued) in 1800ms",
        ],
    },
    "latency_spike": {
        "title": "ML Anomaly: Severe P99 API latency spike on {service}",
        "severity": "high",
        "metric_name": "request_latency_ms",
        "metric_value": 3180.0,
        "latency_ms": 3180.0,
        "error_rate": 18.0,
        "logs": [
            "ERROR [{service}] 504 Gateway Timeout from downstream dependency in 3180ms",
            "ERROR [{service}] N+1 query bottleneck detected on /checkout in 2740ms",
            "WARN [{service}] P99 latency breach (>2000ms), response completed in 2490ms",
            "ERROR [{service}] Thread pool saturation; requests queued latency=3510ms",
            "ERROR [{service}] Circuit breaker half-open due to slow responses in 2990ms",
        ],
    },
    "memory_leak": {
        "title": "ML Anomaly: Memory leak / OOM risk detected on {service}",
        "severity": "high",
        "metric_name": "memory_usage_percent",
        "metric_value": 94.8,
        "latency_ms": 2150.0,
        "error_rate": 15.0,
        "logs": [
            "CRITICAL [{service}] RSS memory at 94.8% of container limit; GC pause in 2150ms",
            "ERROR [{service}] OutOfMemory warning: heap allocation stalled latency=2410ms",
            "WARN [{service}] Cache eviction failing; unbounded listener array in 1680ms",
            "ERROR [{service}] Container memory pressure triggered OOM killer check in 2290ms",
            "ERROR [{service}] Request dropped during stop-the-world GC cycle in 2620ms",
        ],
    },
}


class LogScoreRequest(BaseModel):
    logs: list[str] = Field(..., min_length=1)
    service: str = "api-gateway"
    auto_create: bool = True


class SimulateAnomalyRequest(BaseModel):
    service: str = "api-gateway"
    pattern: Literal["cpu_spike", "db_exhaustion", "latency_spike", "memory_leak"] = "cpu_spike"


@router.get("/analyze")
async def analyze_service_metrics(
    service: str | None = None,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Run anomaly analysis over recent stored metrics."""
    return await anomaly_service.analyze_metrics(db, service=service)


@router.post("/score-logs")
async def score_raw_logs(
    payload: LogScoreRequest,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Score log lines using Isolation Forest and optionally create an incident."""
    result = score_logs(payload.logs)
    created_incident = None

    if result["is_anomaly"] and payload.auto_create:
        feats = result["features"]
        severity = "critical" if feats["error_rate"] >= 0.3 or feats["p99_latency_ms"] >= 2500 else "high"
        incident_data = IncidentCreate(
            title=f"Anomaly detected on {payload.service}",
            description=(
                f"Isolation Forest flagged anomalous logs (score={result['score']:.4f}). "
                f"Error rate: {feats['error_rate']*100:.1f}%, P99 latency: {feats['p99_latency_ms']:.0f}ms."
            ),
            severity=severity,
            service=payload.service,
            source="anomaly_detector",
        )
        created_incident = await incident_service.create_incident(db, incident_data)

        from app.api.routes_ws import manager
        await manager.broadcast({
            "type": "anomaly_detected",
            "data": {"service": payload.service, "score": result["score"], "incident": created_incident},
        })
        await manager.broadcast({
            "type": "incident_created",
            "data": created_incident,
        })

    return {
        **result,
        "incident": created_incident,
    }


@router.post("/simulate")
async def simulate_anomaly(
    payload: SimulateAnomalyRequest,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Simulate an anomalous burst of logs, score with Isolation Forest, record metrics, and alert live."""
    template = _SIMULATION_TEMPLATES[payload.pattern]
    now = datetime.now(timezone.utc)
    iso_ts = now.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    log_lines = [f"[{iso_ts}] {line.format(service=payload.service)}" for line in template["logs"]]
    ml_result = score_logs(log_lines)

    # Record anomalous metrics so dashboard time-series chart spikes live
    now_iso = now.isoformat()
    await execute(
        db,
        "INSERT INTO metrics (service, metric_name, value, timestamp) VALUES (?,?,?,?)",
        (payload.service, template["metric_name"], template["metric_value"], now_iso),
    )
    await execute(
        db,
        "INSERT INTO metrics (service, metric_name, value, timestamp) VALUES (?,?,?,?)",
        (payload.service, "request_latency_ms", template["latency_ms"], now_iso),
    )
    await execute(
        db,
        "INSERT INTO metrics (service, metric_name, value, timestamp) VALUES (?,?,?,?)",
        (payload.service, "error_rate_percent", template["error_rate"], now_iso),
    )

    feats = ml_result["features"]
    incident_data = IncidentCreate(
        title=template["title"].format(service=payload.service),
        description=(
            f"Isolation Forest anomaly score: {ml_result['score']:.4f} | "
            f"Error rate: {feats['error_rate']*100:.1f}% | "
            f"Avg latency: {feats['avg_latency_ms']:.0f}ms | "
            f"Sample log: {log_lines[0]}"
        ),
        severity=template["severity"],
        service=payload.service,
        source="anomaly_detector",
    )
    incident = await incident_service.create_incident(db, incident_data)

    from app.api.routes_ws import manager
    await manager.broadcast({
        "type": "anomaly_detected",
        "data": {
            "service": payload.service,
            "pattern": payload.pattern,
            "score": ml_result["score"],
            "incident": incident,
        },
    })
    await manager.broadcast({
        "type": "incident_created",
        "data": incident,
    })

    return {
        "ml_result": ml_result,
        "incident": incident,
        "logs_injected": log_lines,
    }
