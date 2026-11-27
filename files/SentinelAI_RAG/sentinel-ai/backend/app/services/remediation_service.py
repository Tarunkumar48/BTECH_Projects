from __future__ import annotations

import json
import uuid
from datetime import datetime

import aiosqlite

from app.db.database import execute, fetchone
from app.models.incident import IncidentCreate, IncidentEventCreate
from app.services.incident_service import add_event, create_incident


REMEDIATION_ACTIONS: dict[str, list[str]] = {
    "high_cpu": [
        "Scale horizontally",
        "Restart service",
        "Check for infinite loops",
    ],
    "memory_leak": [
        "Restart service",
        "Increase memory limit",
        "Profile heap allocations",
    ],
    "db_connection": [
        "Restart connection pool",
        "Check DB server health",
        "Increase pool size",
    ],
    "disk_space": [
        "Clean old logs",
        "Expand volume",
        "Archive cold data",
    ],
    "latency_spike": [
        "Scale up instances",
        "Check downstream services",
        "Enable caching",
    ],
}


def suggest_remediation(root_cause: str) -> list[str]:
    """Match root-cause keywords against known remediation playbooks."""
    if not root_cause:
        return ["Investigate further — no root cause identified yet."]

    cause_lower = root_cause.lower()
    suggestions: list[str] = []

    keyword_map = {
        "cpu": "high_cpu",
        "memory": "memory_leak",
        "leak": "memory_leak",
        "oom": "memory_leak",
        "connection": "db_connection",
        "pool": "db_connection",
        "database": "db_connection",
        "disk": "disk_space",
        "storage": "disk_space",
        "log": "disk_space",
        "latency": "latency_spike",
        "slow": "latency_spike",
        "timeout": "latency_spike",
    }

    matched_keys: set[str] = set()
    for keyword, action_key in keyword_map.items():
        if keyword in cause_lower and action_key not in matched_keys:
            matched_keys.add(action_key)
            suggestions.extend(REMEDIATION_ACTIONS[action_key])

    if not suggestions:
        suggestions = [
            "Review application logs for anomalies",
            "Check recent deployments for regressions",
            "Engage domain expert for further analysis",
        ]

    return suggestions


async def execute_remediation(
    db: aiosqlite.Connection,
    incident_id: str,
    action: str,
) -> dict:
    """Log a remediation action on the incident timeline and move status to 'mitigating'."""
    now = datetime.utcnow().isoformat()

    # Record the remediation action as a timeline event
    event = IncidentEventCreate(
        event_type="remediation",
        description=f"Remediation action executed: {action}",
        metadata={"action": action, "executed_at": now},
    )
    event_record = await add_event(db, incident_id, event)

    # Transition incident to "mitigating"
    await execute(
        db,
        "UPDATE incidents SET status = ?, remediation = ?, updated_at = ? WHERE id = ?",
        ("mitigating", action, now, incident_id),
    )

    return {
        "incident_id": incident_id,
        "action": action,
        "status": "mitigating",
        "event": event_record,
    }
