from __future__ import annotations

import aiosqlite

from app.config import settings

DB_PATH = settings.DATABASE_URL

_SCHEMA = """
CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    severity TEXT NOT NULL CHECK(severity IN ('critical','high','medium','low')),
    status TEXT NOT NULL DEFAULT 'detected' CHECK(status IN ('detected','investigating','mitigating','resolved')),
    source TEXT DEFAULT 'manual',
    root_cause TEXT DEFAULT '',
    remediation TEXT DEFAULT '',
    service TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    resolved_at TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS incident_events (
    id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    description TEXT DEFAULT '',
    metadata TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (incident_id) REFERENCES incidents(id)
);

CREATE TABLE IF NOT EXISTS runbooks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT DEFAULT 'general',
    tags TEXT DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service TEXT NOT NULL,
    metric_name TEXT NOT NULL,
    value REAL NOT NULL,
    timestamp TEXT NOT NULL
);
"""


async def get_db():
    """Async generator that yields an aiosqlite connection with busy timeout protection."""
    db = await aiosqlite.connect(DB_PATH, timeout=30.0)
    db.row_factory = aiosqlite.Row
    try:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA busy_timeout = 30000;")
        await db.execute("PRAGMA foreign_keys=ON;")
        yield db
    finally:
        await db.close()


async def init_db() -> None:
    """Create all tables if they do not exist with busy timeout."""
    async with aiosqlite.connect(DB_PATH, timeout=30.0) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA busy_timeout = 30000;")
        await db.executescript(_SCHEMA)
        await db.commit()


async def execute(db: aiosqlite.Connection, sql: str, params: tuple = ()) -> aiosqlite.Cursor:
    """Execute a write query and commit."""
    cursor = await db.execute(sql, params)
    await db.commit()
    return cursor


async def fetchone(db: aiosqlite.Connection, sql: str, params: tuple = ()) -> dict | None:
    """Fetch a single row as a dict, or None."""
    cursor = await db.execute(sql, params)
    row = await cursor.fetchone()
    if row is None:
        return None
    return dict(row)


async def fetchall(db: aiosqlite.Connection, sql: str, params: tuple = ()) -> list[dict]:
    """Fetch all rows as a list of dicts."""
    cursor = await db.execute(sql, params)
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]
