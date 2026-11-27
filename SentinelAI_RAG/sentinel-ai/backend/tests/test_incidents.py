from __future__ import annotations

"""Tests for the incidents REST API."""

import json
import pytest
import aiosqlite
import asyncio
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import init_db


# ---------------------------------------------------------------------------
# Synchronous test client using TestClient (httpx-based, no async needed)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    """Create a TestClient with a fresh temporary SQLite database."""
    import os
    tmp_db = str(tmp_path_factory.mktemp("db") / "test.db")

    # Patch the DB path before the app boots
    import app.config as cfg
    cfg.settings.DATABASE_URL = tmp_db

    import app.db.database as dbmod
    dbmod.DB_PATH = tmp_db

    # Init tables synchronously
    asyncio.run(init_db())

    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


@pytest.fixture
def incident_payload(sample_incident_data):
    return sample_incident_data


# Re-use the sample fixtures from conftest
@pytest.fixture
def sample_incident_data():
    return {
        "title": "API Gateway CPU Spike",
        "description": "CPU at 95% for 10 minutes",
        "severity": "critical",
        "service": "api-gateway",
        "source": "test",
    }


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_root_endpoint(client):
    r = client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "running"
    assert "app" in data


def test_create_incident(client, sample_incident_data):
    r = client.post("/api/incidents/", json=sample_incident_data)
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == sample_incident_data["title"]
    assert body["severity"] == "critical"
    assert "id" in body


def test_list_incidents(client, sample_incident_data):
    # Create one to ensure at least one exists
    client.post("/api/incidents/", json=sample_incident_data)
    r = client.get("/api/incidents/")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert len(r.json()) >= 1


def test_get_incident_by_id(client, sample_incident_data):
    created = client.post("/api/incidents/", json=sample_incident_data).json()
    r = client.get(f"/api/incidents/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


def test_get_incident_not_found(client):
    r = client.get("/api/incidents/nonexistent-id-9999")
    assert r.status_code == 404


def test_update_incident_status(client, sample_incident_data):
    created = client.post("/api/incidents/", json=sample_incident_data).json()
    r = client.patch(
        f"/api/incidents/{created['id']}",
        json={"status": "investigating"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "investigating"


def test_resolve_incident_sets_resolved_at(client, sample_incident_data):
    created = client.post("/api/incidents/", json=sample_incident_data).json()
    r = client.patch(
        f"/api/incidents/{created['id']}",
        json={"status": "resolved"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "resolved"
    # resolved_at should be set (non-empty string)
    assert body.get("resolved_at", "") != ""


def test_filter_incidents_by_severity(client):
    # Create a low-severity incident
    client.post(
        "/api/incidents/",
        json={"title": "Low test", "severity": "low", "service": "test-svc"},
    )
    r = client.get("/api/incidents/?severity=low")
    assert r.status_code == 200
    for inc in r.json():
        assert inc["severity"] == "low"


def test_incident_events_timeline(client, sample_incident_data):
    created = client.post("/api/incidents/", json=sample_incident_data).json()
    r = client.get(f"/api/incidents/{created['id']}/events")
    assert r.status_code == 200
    events = r.json()
    assert isinstance(events, list)
    # At minimum a "created" event should exist
    assert any(e["event_type"] == "created" for e in events)
