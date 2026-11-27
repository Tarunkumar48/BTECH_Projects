from __future__ import annotations

import statistics
from datetime import datetime, timedelta

import aiosqlite

from app.db.database import fetchall
from app.models.incident import IncidentCreate
from app.services.incident_service import create_incident


# ---------------------------------------------------------------------------
# Threshold-based fallback when ML model is unavailable
# ---------------------------------------------------------------------------
_THRESHOLDS: dict[str, dict[str, float]] = {
    "cpu_usage_percent": {"warning": 80.0, "critical": 95.0},
    "memory_usage_percent": {"warning": 85.0, "critical": 95.0},
    "request_latency_ms": {"warning": 500.0, "critical": 2000.0},
    "error_rate_percent": {"warning": 5.0, "critical": 10.0},
    "active_connections": {"warning": 400.0, "critical": 800.0},
}


def _threshold_detect(metric_name: str, values: list[float]) -> list[dict]:
    """Simple threshold + z-score anomaly detection (no ML dependency)."""
    anomalies: list[dict] = []
    thresholds = _THRESHOLDS.get(metric_name)

    if not values:
        return anomalies

    mean = statistics.mean(values)
    stdev = statistics.pstdev(values) if len(values) > 1 else 0.0

    for val in values:
        reasons: list[str] = []

        # Threshold check
        if thresholds:
            if val >= thresholds["critical"]:
                reasons.append(f"exceeds critical threshold ({thresholds['critical']})")
            elif val >= thresholds["warning"]:
                reasons.append(f"exceeds warning threshold ({thresholds['warning']})")

        # Z-score check (> 2.5 standard deviations from mean)
        if stdev > 0 and abs(val - mean) / stdev > 2.5:
            reasons.append(f"z-score outlier (mean={mean:.2f}, stdev={stdev:.2f})")

        if reasons:
            anomalies.append({
                "value": val,
                "mean": round(mean, 2),
                "stdev": round(stdev, 2),
                "reasons": reasons,
            })

    return anomalies


async def analyze_metrics(
    db: aiosqlite.Connection,
    service: str | None = None,
) -> dict:
    """Fetch recent metrics and run anomaly detection, returning scores and flagged anomalies."""
    cutoff = (datetime.utcnow() - timedelta(hours=24)).isoformat()

    if service:
        rows = await fetchall(
            db,
            "SELECT * FROM metrics WHERE service = ? AND timestamp >= ? ORDER BY timestamp DESC",
            (service, cutoff),
        )
    else:
        rows = await fetchall(
            db,
            "SELECT * FROM metrics WHERE timestamp >= ? ORDER BY timestamp DESC",
            (cutoff,),
        )

    # Group values by (service, metric_name)
    grouped: dict[tuple[str, str], list[float]] = {}
    for row in rows:
        key = (row["service"], row["metric_name"])
        grouped.setdefault(key, []).append(row["value"])

    results: list[dict] = []
    total_anomalies = 0

    # Try ML-based detection first, fall back to thresholds
    for (svc, metric_name), values in grouped.items():
        try:
            from app.ml.anomaly_detector import detect_anomalies as ml_detect
            anomalies = ml_detect(metric_name, values)
        except Exception:
            anomalies = _threshold_detect(metric_name, values)

        if anomalies:
            total_anomalies += len(anomalies)

        results.append({
            "service": svc,
            "metric_name": metric_name,
            "data_points": len(values),
            "mean": round(statistics.mean(values), 2) if values else 0,
            "anomaly_count": len(anomalies),
            "anomalies": anomalies,
        })

    return {
        "analyzed_metrics": len(results),
        "total_anomalies": total_anomalies,
        "details": results,
    }


async def check_and_alert(db: aiosqlite.Connection) -> list[dict]:
    """Run anomaly analysis and auto-create incidents for critical findings."""
    analysis = await analyze_metrics(db)
    created_incidents: list[dict] = []

    for detail in analysis["details"]:
        if detail["anomaly_count"] == 0:
            continue

        # Only auto-create incidents for genuinely critical anomalies
        critical_anomalies = [
            a for a in detail["anomalies"]
            if any("critical" in r for r in a.get("reasons", []))
        ]
        if not critical_anomalies:
            continue

        incident_data = IncidentCreate(
            title=f"Anomaly detected: {detail['metric_name']} on {detail['service']}",
            description=(
                f"Automated anomaly detection flagged {len(critical_anomalies)} critical "
                f"anomalies for {detail['metric_name']} on service {detail['service']}. "
                f"Mean value: {detail['mean']}."
            ),
            severity="critical",
            service=detail["service"],
            source="anomaly_detector",
        )
        incident = await create_incident(db, incident_data)
        created_incidents.append(incident)

    return created_incidents
