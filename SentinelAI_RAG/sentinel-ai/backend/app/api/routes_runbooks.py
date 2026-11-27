from __future__ import annotations

import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

import aiosqlite

from app.db.database import execute, fetchall, fetchone, get_db
from app.models.runbook import RunbookCreate, RunbookResponse

router = APIRouter(prefix="/api/runbooks", tags=["runbooks"])


@router.get("/", response_model=list[RunbookResponse])
async def list_runbooks(
    category: str | None = None,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Return all runbooks, optionally filtered by category."""
    if category:
        rows = await fetchall(
            db,
            "SELECT * FROM runbooks WHERE category = ? ORDER BY created_at DESC",
            (category,),
        )
    else:
        rows = await fetchall(db, "SELECT * FROM runbooks ORDER BY created_at DESC")

    # Deserialise tags from JSON string
    for row in rows:
        if isinstance(row.get("tags"), str):
            row["tags"] = json.loads(row["tags"])
    return rows


@router.post("/", response_model=RunbookResponse, status_code=201)
async def create_runbook(
    data: RunbookCreate,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Create a new runbook and optionally ingest it into the RAG engine."""
    runbook_id = uuid.uuid4().hex
    now = datetime.utcnow().isoformat()

    await execute(
        db,
        """INSERT INTO runbooks (id, title, content, category, tags, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?)""",
        (
            runbook_id,
            data.title,
            data.content,
            data.category,
            json.dumps(data.tags),
            now,
            now,
        ),
    )

    # Ingest into the RAG knowledge base (best-effort) using the exact runbook_id
    try:
        from app.rag.engine import ingest_document
        await ingest_document(data.title, data.content, data.category, doc_id=runbook_id)
    except Exception:
        pass  # RAG engine may not be initialised yet

    row = await fetchone(db, "SELECT * FROM runbooks WHERE id = ?", (runbook_id,))
    if row and isinstance(row.get("tags"), str):
        row["tags"] = json.loads(row["tags"])
    return row


@router.get("/{runbook_id}", response_model=RunbookResponse)
async def get_runbook(
    runbook_id: str,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Retrieve a single runbook by ID."""
    row = await fetchone(db, "SELECT * FROM runbooks WHERE id = ?", (runbook_id,))
    if row is None:
        raise HTTPException(status_code=404, detail="Runbook not found")
    if isinstance(row.get("tags"), str):
        row["tags"] = json.loads(row["tags"])
    return row


@router.delete("/{runbook_id}", status_code=204)
async def delete_runbook(
    runbook_id: str,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Delete a runbook from SQLite and the RAG vector store."""
    existing = await fetchone(db, "SELECT id FROM runbooks WHERE id = ?", (runbook_id,))
    if existing is None:
        raise HTTPException(status_code=404, detail="Runbook not found")
    await execute(db, "DELETE FROM runbooks WHERE id = ?", (runbook_id,))
    try:
        from app.rag.engine import delete_document
        await delete_document(runbook_id)
    except Exception:
        pass
    return None
