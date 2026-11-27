from __future__ import annotations

"""End-to-end API tests covering health, metrics, anomaly simulator, RAG, and WebSocket."""

import asyncio
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.database import init_db
from app.main import app


@pytest.fixture(scope="module")
def e2e_client(tmp_path_factory):
    """Create a TestClient backed by an isolated temporary database and vector dir."""
    tmp_dir = tmp_path_factory.mktemp("e2e")
    tmp_db = str(tmp_dir / "e2e_test.db")
    tmp_chroma = str(tmp_dir / "chroma")

    import app.config as cfg
    import app.db.database as dbmod
    from app.rag.engine import RAGEngine

    cfg.settings.DATABASE_URL = tmp_db
    cfg.settings.CHROMA_PERSIST_DIR = tmp_chroma
    dbmod.DB_PATH = tmp_db
    RAGEngine.reset_instance()

    asyncio.run(init_db())

    with TestClient(app, raise_server_exceptions=True) as client:
        yield client

    RAGEngine.reset_instance()


def test_sre_probes(e2e_client: TestClient):
    r_health = e2e_client.get("/healthz")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "healthy"
    assert "X-Response-Time-Ms" in r_health.headers

    r_ready = e2e_client.get("/readyz")
    assert r_ready.status_code == 200
    assert r_ready.json()["status"] == "ready"


def test_metrics_health_schema_matches_frontend(e2e_client: TestClient):
    r = e2e_client.get("/api/metrics/health")
    assert r.status_code == 200
    data = r.json()
    assert data["total_incidents"] >= 8
    assert isinstance(data["services"], list) and len(data["services"]) >= 5
    for svc in data["services"]:
        assert "name" in svc
        assert svc["status"] in ("healthy", "degraded", "critical")
        assert "incident_count" in svc


def test_metrics_timeseries_returns_chart_buckets(e2e_client: TestClient):
    r = e2e_client.get("/api/metrics/timeseries")
    assert r.status_code == 200
    series = r.json()
    assert isinstance(series, list)
    assert len(series) >= 5
    first = series[0]
    assert "time" in first
    assert isinstance(first["latency"], (int, float))
    assert isinstance(first["errors"], (int, float))


def test_anomaly_score_logs_and_analyze(e2e_client: TestClient):
    sample_file = Path(__file__).resolve().parent.parent / "data" / "sample_logs" / "anomalous.log"
    lines = sample_file.read_text(encoding="utf-8").splitlines()

    r = e2e_client.post(
        "/api/anomaly/score-logs",
        json={"logs": lines, "service": "payment-service", "auto_create": True},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["parsed_lines"] == len(lines)
    assert body["is_anomaly"] is True
    assert body["incident"] is not None
    assert body["incident"]["service"] == "payment-service"

    r_an = e2e_client.get("/api/anomaly/analyze")
    assert r_an.status_code == 200
    assert r_an.json()["analyzed_metrics"] > 0


def test_anomaly_simulate_and_websocket_broadcast(e2e_client: TestClient):
    with e2e_client.websocket_connect("/ws/events") as ws:
        r = e2e_client.post(
            "/api/anomaly/simulate",
            json={"service": "api-gateway", "pattern": "db_exhaustion"},
        )
        assert r.status_code == 200
        sim = r.json()
        assert sim["ml_result"]["is_anomaly"] is True
        inc_id = sim["incident"]["id"]

        msg1 = ws.receive_json()
        msg2 = ws.receive_json()
        types = {msg1["type"], msg2["type"]}
        assert "anomaly_detected" in types
        assert "incident_created" in types

    # Diagnose the newly simulated incident
    r_diag = e2e_client.post(f"/api/incidents/{inc_id}/diagnose")
    assert r_diag.status_code == 200
    diag = r_diag.json()
    assert len(diag.get("sources", [])) > 0

    # Verify root_cause persisted on incident after diagnosis
    r_inc = e2e_client.get(f"/api/incidents/{inc_id}")
    assert r_inc.status_code == 200
    assert r_inc.json()["root_cause"] != ""


def test_runbook_rag_sync_and_query(e2e_client: TestClient):
    status_res = e2e_client.get("/api/rag/status")
    assert status_res.status_code == 200
    assert status_res.json()["indexed_chunks"] > 0

    created = e2e_client.post(
        "/api/runbooks/",
        json={
            "title": "Kafka Consumer Lag Runbook",
            "content": "When kafka_consumer_lag_zulu exceeds 50000 messages, scale consumer group partitions.",
            "category": "infrastructure",
            "tags": ["kafka"],
        },
    )
    assert created.status_code == 201
    rb_id = created.json()["id"]

    rag_res = e2e_client.post(
        "/api/rag/query",
        json={"question": "What to do when kafka_consumer_lag_zulu exceeds 50000?"},
    )
    assert rag_res.status_code == 200
    assert len(rag_res.json()["sources"]) > 0

    del_res = e2e_client.delete(f"/api/runbooks/{rb_id}")
    assert del_res.status_code == 204
