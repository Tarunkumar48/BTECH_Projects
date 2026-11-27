from __future__ import annotations

import json
import random
import uuid
from datetime import datetime, timedelta

import aiosqlite

from app.db.database import execute, fetchone

# ---------------------------------------------------------------------------
# Seed catalogue — realistic incident & metric data
# ---------------------------------------------------------------------------

_SERVICES = [
    "api-gateway",
    "auth-service",
    "payment-service",
    "user-service",
    "notification-service",
]

_SEED_INCIDENTS = [
    {
        "title": "High CPU utilization on api-gateway",
        "description": "CPU usage sustained above 92% for over 15 minutes causing request queuing.",
        "severity": "critical",
        "status": "investigating",
        "source": "prometheus",
        "service": "api-gateway",
        "root_cause": "Unbounded regex in request validation middleware",
        "remediation": "",
    },
    {
        "title": "Database connection pool exhausted on payment-service",
        "description": "All 50 connections in the pool are occupied; new transactions are timing out.",
        "severity": "critical",
        "status": "mitigating",
        "source": "datadog",
        "service": "payment-service",
        "root_cause": "Long-running queries holding connections during peak checkout window",
        "remediation": "Increased pool size to 100 and killed stale queries",
    },
    {
        "title": "Memory leak detected in auth-service",
        "description": "RSS memory growing linearly; OOM kill expected within 2 hours.",
        "severity": "high",
        "status": "investigating",
        "source": "grafana",
        "service": "auth-service",
        "root_cause": "JWT verification cache never evicts expired tokens",
        "remediation": "",
    },
    {
        "title": "Elevated 5xx error rate on user-service",
        "description": "Error rate jumped from 0.1% to 4.7% after latest deployment.",
        "severity": "high",
        "status": "detected",
        "source": "sentry",
        "service": "user-service",
        "root_cause": "",
        "remediation": "",
    },
    {
        "title": "SSL certificate expiring in 48 hours for api-gateway",
        "description": "Let's Encrypt certificate renewal failed due to DNS challenge misconfiguration.",
        "severity": "medium",
        "status": "mitigating",
        "source": "certbot",
        "service": "api-gateway",
        "root_cause": "DNS TXT record propagation delay",
        "remediation": "Switched to HTTP-01 challenge and triggered manual renewal",
    },
    {
        "title": "Notification delivery latency spike",
        "description": "P99 email delivery latency increased from 2s to 45s.",
        "severity": "medium",
        "status": "resolved",
        "source": "custom",
        "service": "notification-service",
        "root_cause": "Upstream SMTP relay rate-limiting during bulk campaign",
        "remediation": "Implemented exponential back-off and switched to secondary relay",
    },
    {
        "title": "Disk space warning on payment-service logs volume",
        "description": "/var/log partition at 89% utilization; projected to fill within 6 hours.",
        "severity": "low",
        "status": "resolved",
        "source": "nagios",
        "service": "payment-service",
        "root_cause": "Debug logging left enabled after troubleshooting session",
        "remediation": "Rotated logs, disabled debug level, added log-rotation cron",
    },
    {
        "title": "Intermittent 401 errors from auth-service",
        "description": "~2% of valid tokens rejected with 401 during rolling deployment.",
        "severity": "low",
        "status": "detected",
        "source": "manual",
        "service": "auth-service",
        "root_cause": "",
        "remediation": "",
    },
]

_EVENT_TEMPLATES: dict[str, list[dict]] = {
    "investigating": [
        {"event_type": "created", "description": "Incident created automatically from monitoring alert."},
        {"event_type": "assigned", "description": "Assigned to on-call SRE team."},
        {"event_type": "note", "description": "Initial triage started; reviewing dashboards."},
    ],
    "mitigating": [
        {"event_type": "created", "description": "Incident created from automated threshold breach."},
        {"event_type": "status_change", "description": "Status changed to investigating."},
        {"event_type": "status_change", "description": "Mitigation actions applied; monitoring impact."},
    ],
    "detected": [
        {"event_type": "created", "description": "Incident detected by monitoring system."},
        {"event_type": "note", "description": "Awaiting triage from on-call engineer."},
    ],
    "resolved": [
        {"event_type": "created", "description": "Incident created from alert."},
        {"event_type": "status_change", "description": "Investigation started."},
        {"event_type": "resolved", "description": "Root cause addressed and incident resolved."},
    ],
}

_METRIC_DEFS: list[dict] = [
    {"metric_name": "cpu_usage_percent", "base": 45.0, "jitter": 20.0},
    {"metric_name": "memory_usage_percent", "base": 60.0, "jitter": 15.0},
    {"metric_name": "request_latency_ms", "base": 120.0, "jitter": 80.0},
    {"metric_name": "error_rate_percent", "base": 0.5, "jitter": 2.0},
    {"metric_name": "active_connections", "base": 150.0, "jitter": 100.0},
]


async def seed_if_empty(db: aiosqlite.Connection) -> None:
    """Populate the database with realistic seed data when it is empty."""
    row = await fetchone(db, "SELECT COUNT(*) AS cnt FROM incidents")
    if row and row["cnt"] > 0:
        return

    now = datetime.utcnow()

    # --- Seed incidents + events -------------------------------------------
    for idx, inc in enumerate(_SEED_INCIDENTS):
        incident_id = uuid.uuid4().hex
        created = (now - timedelta(hours=random.randint(1, 72))).isoformat()
        resolved_at = now.isoformat() if inc["status"] == "resolved" else ""

        await execute(
            db,
            """INSERT INTO incidents
               (id, title, description, severity, status, source,
                root_cause, remediation, service, created_at, updated_at, resolved_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                incident_id,
                inc["title"],
                inc["description"],
                inc["severity"],
                inc["status"],
                inc["source"],
                inc["root_cause"],
                inc["remediation"],
                inc["service"],
                created,
                now.isoformat(),
                resolved_at,
            ),
        )

        events = _EVENT_TEMPLATES.get(inc["status"], _EVENT_TEMPLATES["detected"])
        for ev_idx, ev in enumerate(events):
            ev_time = (
                datetime.fromisoformat(created) + timedelta(minutes=ev_idx * 10)
            ).isoformat()
            await execute(
                db,
                """INSERT INTO incident_events
                   (id, incident_id, event_type, description, metadata, created_at)
                   VALUES (?,?,?,?,?,?)""",
                (
                    uuid.uuid4().hex,
                    incident_id,
                    ev["event_type"],
                    ev["description"],
                    json.dumps({}),
                    ev_time,
                ),
            )

    # --- Seed metrics (24 hourly intervals + per-service snapshots) ----------
    for hr in range(24):
        ts = (now - timedelta(hours=23 - hr)).replace(second=0, microsecond=0).isoformat()
        spike = 35.0 if hr >= 20 else 0.0
        for service in _SERVICES:
            for mdef in _METRIC_DEFS:
                jitter = random.uniform(-mdef["jitter"] * 0.4, mdef["jitter"] * 0.4)
                extra = spike if (mdef["metric_name"] == "request_latency_ms" and service == "api-gateway") else 0.0
                if mdef["metric_name"] == "error_rate_percent" and hr >= 21 and service == "api-gateway":
                    extra = 4.2
                value = round(max(0.0, mdef["base"] + jitter + extra), 2)
                await execute(
                    db,
                    """INSERT INTO metrics (service, metric_name, value, timestamp)
                       VALUES (?,?,?,?)""",
                    (service, mdef["metric_name"], value, ts),
                )

    # --- Seed runbooks & ingest into RAG engine ---------------------------
    from pathlib import Path
    from app.rag.engine import RAGEngine

    runbooks_dir = Path(__file__).resolve().parent.parent.parent / "data" / "runbooks"
    if runbooks_dir.exists():
        rag_engine = RAGEngine.get_instance()
        for md_file in runbooks_dir.glob("*.md"):
            content = md_file.read_text(encoding="utf-8")
            title = md_file.stem.replace("-", " ").title()
            category = "infrastructure"
            if "database" in md_file.stem:
                category = "database"
            elif "latency" in md_file.stem or "leak" in md_file.stem:
                category = "application"

            rb_id = uuid.uuid4().hex[:12]
            # Insert into SQLite runbooks table
            await execute(
                db,
                """INSERT INTO runbooks (id, title, content, category, tags, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (
                    rb_id,
                    title,
                    content,
                    category,
                    json.dumps([category, md_file.stem]),
                    now.isoformat(),
                    now.isoformat(),
                ),
            )
            # Ingest into vector store
            try:
                rag_engine.ingest_runbook(
                    title=title,
                    content=content,
                    runbook_id=rb_id,
                    category=category,
                )
            except Exception:
                pass

    await db.commit()
