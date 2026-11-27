from __future__ import annotations

import json
import uuid
from datetime import datetime

import aiosqlite

from app.db.database import execute, fetchall, fetchone
from app.models.incident import IncidentCreate, IncidentEventCreate, IncidentUpdate


async def create_incident(db: aiosqlite.Connection, data: IncidentCreate) -> dict:
    """Insert a new incident and its initial 'created' timeline event."""
    incident_id = uuid.uuid4().hex
    now = datetime.utcnow().isoformat()

    await execute(
        db,
        """INSERT INTO incidents
           (id, title, description, severity, status, source,
            root_cause, remediation, service, created_at, updated_at, resolved_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            incident_id,
            data.title,
            data.description,
            data.severity,
            "detected",
            data.source,
            "",
            "",
            data.service,
            now,
            now,
            "",
        ),
    )

    # Automatically record a "created" event on the timeline
    await execute(
        db,
        """INSERT INTO incident_events
           (id, incident_id, event_type, description, metadata, created_at)
           VALUES (?,?,?,?,?,?)""",
        (
            uuid.uuid4().hex,
            incident_id,
            "created",
            f"Incident created: {data.title}",
            json.dumps({"source": data.source}),
            now,
        ),
    )

    return await get_incident(db, incident_id)  # type: ignore[return-value]


async def get_incidents(
    db: aiosqlite.Connection,
    status: str | None = None,
    severity: str | None = None,
    service: str | None = None,
) -> list[dict]:
    """Return incidents with optional filters, newest first."""
    clauses: list[str] = []
    params: list[str] = []

    if status:
        clauses.append("status = ?")
        params.append(status)
    if severity:
        clauses.append("severity = ?")
        params.append(severity)
    if service:
        clauses.append("service = ?")
        params.append(service)

    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    sql = f"SELECT * FROM incidents{where} ORDER BY created_at DESC"
    return await fetchall(db, sql, tuple(params))


async def get_incident(db: aiosqlite.Connection, incident_id: str) -> dict | None:
    """Return a single incident by ID, or None."""
    return await fetchone(db, "SELECT * FROM incidents WHERE id = ?", (incident_id,))


async def update_incident(
    db: aiosqlite.Connection,
    incident_id: str,
    data: IncidentUpdate,
) -> dict:
    """Update mutable fields on an incident and record a status-change event if applicable."""
    existing = await get_incident(db, incident_id)
    if existing is None:
        raise ValueError(f"Incident {incident_id} not found")

    now = datetime.utcnow().isoformat()
    new_status = data.status if data.status is not None else existing["status"]
    new_root_cause = data.root_cause if data.root_cause is not None else existing["root_cause"]
    new_remediation = data.remediation if data.remediation is not None else existing["remediation"]
    resolved_at = existing["resolved_at"]

    if new_status == "resolved" and existing["status"] != "resolved":
        resolved_at = now

    await execute(
        db,
        """UPDATE incidents
           SET status = ?, root_cause = ?, remediation = ?,
               updated_at = ?, resolved_at = ?
           WHERE id = ?""",
        (new_status, new_root_cause, new_remediation, now, resolved_at, incident_id),
    )

    # Record a timeline event when the status actually changes
    if data.status is not None and data.status != existing["status"]:
        await execute(
            db,
            """INSERT INTO incident_events
               (id, incident_id, event_type, description, metadata, created_at)
               VALUES (?,?,?,?,?,?)""",
            (
                uuid.uuid4().hex,
                incident_id,
                "status_change",
                f"Status changed from {existing['status']} to {data.status}",
                json.dumps({"old_status": existing["status"], "new_status": data.status}),
                now,
            ),
        )

    return await get_incident(db, incident_id)  # type: ignore[return-value]


async def add_event(
    db: aiosqlite.Connection,
    incident_id: str,
    event: IncidentEventCreate,
) -> dict:
    """Append an event to an incident's timeline."""
    event_id = uuid.uuid4().hex
    now = datetime.utcnow().isoformat()

    await execute(
        db,
        """INSERT INTO incident_events
           (id, incident_id, event_type, description, metadata, created_at)
           VALUES (?,?,?,?,?,?)""",
        (
            event_id,
            incident_id,
            event.event_type,
            event.description,
            json.dumps(event.metadata),
            now,
        ),
    )

    return await fetchone(  # type: ignore[return-value]
        db,
        "SELECT * FROM incident_events WHERE id = ?",
        (event_id,),
    )


async def get_events(db: aiosqlite.Connection, incident_id: str) -> list[dict]:
    """Return all timeline events for an incident, oldest first."""
    rows = await fetchall(
        db,
        "SELECT * FROM incident_events WHERE incident_id = ? ORDER BY created_at ASC",
        (incident_id,),
    )
    # Deserialise the JSON metadata column
    for row in rows:
        if isinstance(row.get("metadata"), str):
            row["metadata"] = json.loads(row["metadata"])
    return rows
