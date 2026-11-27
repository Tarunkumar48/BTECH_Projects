from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# conftest.py — shared pytest fixtures for SentinelAI backend tests
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_incident_data() -> dict:
    """Minimal valid IncidentCreate payload."""
    return {
        "title": "Test: High CPU on api-gateway",
        "description": "CPU utilisation at 95%",
        "severity": "high",
        "service": "api-gateway",
        "source": "test",
    }


@pytest.fixture
def sample_runbook_data() -> dict:
    """Minimal valid RunbookCreate payload."""
    return {
        "title": "Test Runbook: High CPU",
        "content": "## Symptoms\nHigh CPU usage.\n\n## Resolution\nRestart the service.",
        "category": "infrastructure",
        "tags": ["cpu", "infrastructure"],
    }
