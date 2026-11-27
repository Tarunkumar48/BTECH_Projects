from __future__ import annotations

from datetime import datetime, timezone

import aiosqlite
from fastapi import APIRouter, Depends

from app.db.database import execute, fetchall, get_db
from app.models.metric import HealthSummary, MetricCreate, MetricResponse

router = APIRouter(prefix="/api/metrics", tags=["metrics"])

_CORE_SERVICES = [
    "api-gateway",
    "auth-service",
    "payment-service",
    "user-service",
    "notification-service",
]


@router.get("/", response_model=list[MetricResponse])
async def list_metrics(
    service: str | None = None,
    limit: int = 100,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Return recent metrics, optionally filtered by service."""
    if service:
        rows = await fetchall(
            db,
            "SELECT * FROM metrics WHERE service = ? ORDER BY timestamp DESC LIMIT ?",
            (service, limit),
        )
    else:
        rows = await fetchall(
            db,
            "SELECT * FROM metrics ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        )
    return rows


@router.get("/timeseries")
async def metrics_timeseries(
    service: str | None = None,
    limit: int = 24,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Return time-ordered latency and error metrics formatted for dashboard charts."""
    params: tuple = ()
    where = ""
    if service:
        where = "WHERE service = ?"
        params = (service,)

    rows = await fetchall(
        db,
        f"""SELECT metric_name, value, timestamp
            FROM metrics
            {where}
            ORDER BY timestamp ASC""",
        params,
    )

    # Group paired latency & error readings into chronological chart buckets
    buckets: dict[str, dict] = {}
    for row in rows:
        ts = row["timestamp"]
        # Bucket by hour/minute slice (YYYY-MM-DDTHH:MM) for clean visual grouping
        bucket_key = ts[:16]
        if bucket_key not in buckets:
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                label = dt.strftime("%H:%M")
            except ValueError:
                label = ts[11:16] or ts
            buckets[bucket_key] = {
                "time": label,
                "timestamp": ts,
                "_latencies": [],
                "_errors": [],
            }

        mname = row["metric_name"]
        val = float(row["value"])
        if mname == "request_latency_ms":
            buckets[bucket_key]["_latencies"].append(val)
        elif mname == "error_rate_percent":
            buckets[bucket_key]["_errors"].append(val)

    series = []
    for key in sorted(buckets.keys())[-limit:]:
        b = buckets[key]
        if not b["_latencies"] and not b["_errors"]:
            continue
        avg_lat = round(sum(b["_latencies"]) / len(b["_latencies"]), 1) if b["_latencies"] else 110.0
        avg_err = round(sum(b["_errors"]) / len(b["_errors"]), 2) if b["_errors"] else 0.4
        series.append({
            "time": b["time"],
            "latency": avg_lat,
            "errors": avg_err,
        })

    return series


@router.get("/health", response_model=HealthSummary)
async def health_summary(
    db: aiosqlite.Connection = Depends(get_db),
):
    """Aggregated health overview: incident counts by severity/status and per-service status."""
    total_rows = await fetchall(db, "SELECT COUNT(*) AS cnt FROM incidents")
    total = total_rows[0]["cnt"] if total_rows else 0

    severity_rows = await fetchall(
        db,
        "SELECT severity, COUNT(*) AS cnt FROM incidents GROUP BY severity",
    )
    by_severity = {row["severity"]: row["cnt"] for row in severity_rows}

    status_rows = await fetchall(
        db,
        "SELECT status, COUNT(*) AS cnt FROM incidents GROUP BY status",
    )
    by_status = {row["status"]: row["cnt"] for row in status_rows}

    service_rows = await fetchall(
        db,
        """SELECT service,
                  COUNT(*) AS incident_count,
                  SUM(CASE WHEN status != 'resolved' THEN 1 ELSE 0 END) AS active_count,
                  SUM(CASE WHEN status != 'resolved' AND severity = 'critical' THEN 1 ELSE 0 END) AS critical_active,
                  MAX(CASE WHEN status != 'resolved' THEN title ELSE NULL END) AS latest_incident
           FROM incidents
           WHERE service != ''
           GROUP BY service""",
    )
    by_svc = {row["service"]: row for row in service_rows}
    all_service_names = list(dict.fromkeys([*_CORE_SERVICES, *by_svc.keys()]))

    services = []
    for svc_name in all_service_names:
        row = by_svc.get(svc_name)
        if not row or (row["active_count"] or 0) == 0:
            services.append({
                "name": svc_name,
                "status": "healthy",
                "incident_count": 0,
                "latest_incident": None,
            })
        else:
            active_cnt = int(row["active_count"] or 0)
            crit_cnt = int(row["critical_active"] or 0)
            status = "critical" if crit_cnt > 0 else "degraded"
            services.append({
                "name": svc_name,
                "status": status,
                "incident_count": active_cnt,
                "latest_incident": row["latest_incident"],
            })

    return HealthSummary(
        total_incidents=total,
        by_severity=by_severity,
        by_status=by_status,
        services=services,
    )


@router.post("/", response_model=MetricResponse, status_code=201)
async def record_metric(
    data: MetricCreate,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Record a new metric data point."""
    now = datetime.now(timezone.utc).isoformat()

    cursor = await execute(
        db,
        "INSERT INTO metrics (service, metric_name, value, timestamp) VALUES (?,?,?,?)",
        (data.service, data.metric_name, data.value, now),
    )

    return {
        "id": cursor.lastrowid,
        "service": data.service,
        "metric_name": data.metric_name,
        "value": data.value,
        "timestamp": now,
    }
