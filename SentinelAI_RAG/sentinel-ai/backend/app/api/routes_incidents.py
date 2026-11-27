from __future__ import annotations

import json

from fastapi import APIRouter, Body, Depends, HTTPException

import aiosqlite

from app.db.database import get_db
from app.models.incident import (
    IncidentCreate,
    IncidentEventCreate,
    IncidentEventResponse,
    IncidentResponse,
    IncidentUpdate,
)
from app.services import incident_service, remediation_service

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def _parse_event_metadata(event: dict) -> dict:
    """Ensure event metadata is a dict (may be JSON string from SQLite)."""
    md = event.get("metadata", {})
    if isinstance(md, str):
        md = json.loads(md)
    event["metadata"] = md
    return event


# ---- Endpoints -----------------------------------------------------------

@router.get("/", response_model=list[IncidentResponse])
async def list_incidents(
    status: str | None = None,
    severity: str | None = None,
    service: str | None = None,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Return all incidents, optionally filtered by status, severity, or service."""
    return await incident_service.get_incidents(db, status=status, severity=severity, service=service)


@router.post("/", response_model=IncidentResponse, status_code=201)
async def create_incident(
    data: IncidentCreate,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Create a new incident and broadcast the event over WebSocket."""
    incident = await incident_service.create_incident(db, data)

    # Broadcast to connected WebSocket clients
    from app.api.routes_ws import manager
    await manager.broadcast({
        "type": "incident_created",
        "data": incident,
    })

    return incident


@router.get("/{incident_id}", response_model=IncidentResponse)
async def get_incident(
    incident_id: str,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Retrieve a single incident by ID."""
    incident = await incident_service.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.patch("/{incident_id}", response_model=IncidentResponse)
async def update_incident(
    incident_id: str,
    data: IncidentUpdate,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Update an incident's status/root_cause/remediation and broadcast the change."""
    existing = await incident_service.get_incident(db, incident_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    updated = await incident_service.update_incident(db, incident_id, data)

    from app.api.routes_ws import manager
    await manager.broadcast({
        "type": "incident_updated",
        "data": updated,
    })

    return updated


@router.get("/{incident_id}/events", response_model=list[IncidentEventResponse])
async def get_events(
    incident_id: str,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Return the full timeline of events for an incident."""
    existing = await incident_service.get_incident(db, incident_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    events = await incident_service.get_events(db, incident_id)
    return [_parse_event_metadata(e) for e in events]


@router.post("/{incident_id}/diagnose")
async def diagnose_incident(
    incident_id: str,
    body: dict | None = Body(default=None),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Trigger RAG-powered diagnosis for an incident."""
    incident = await incident_service.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    diag_input = dict(incident)
    if body and body.get("logs"):
        diag_input["logs"] = body["logs"]

    try:
        from app.rag.engine import diagnose_incident as rag_diagnose
        diagnosis = await rag_diagnose(diag_input)
    except Exception as exc:
        diagnosis = {
            "diagnosis": f"RAG engine unavailable: {exc}. Manual investigation required.",
            "sources": [],
            "suggested_actions": [],
            "confidence": 0.0,
        }

    # Persist diagnosis as root_cause if empty so it survives page reloads
    diag_text = diagnosis.get("diagnosis", "Diagnosis performed")
    if not incident.get("root_cause") and diag_text:
        await incident_service.update_incident(
            db,
            incident_id,
            IncidentUpdate(
                root_cause=diag_text[:1200],
                status="investigating" if incident.get("status") == "detected" else None,
            ),
        )

    # Record diagnosis as a timeline event
    event = IncidentEventCreate(
        event_type="diagnosis",
        description=diag_text,
        metadata={
            "sources": diagnosis.get("sources", []),
            "suggested_actions": diagnosis.get("suggested_actions", []),
            "confidence": diagnosis.get("confidence", 0.0),
        },
    )
    await incident_service.add_event(db, incident_id, event)

    # Broadcast
    from app.api.routes_ws import manager
    await manager.broadcast({
        "type": "diagnosis_complete",
        "data": {"incident_id": incident_id, "diagnosis": diagnosis},
    })

    return diagnosis


@router.post("/{incident_id}/remediate")
async def remediate_incident(
    incident_id: str,
    body: dict,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Execute a remediation action on an incident."""
    incident = await incident_service.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    action = body.get("action", "")
    if not action:
        raise HTTPException(status_code=400, detail="'action' field is required")

    result = await remediation_service.execute_remediation(db, incident_id, action)

    from app.api.routes_ws import manager
    await manager.broadcast({
        "type": "remediation_executed",
        "data": result,
    })

    return result
