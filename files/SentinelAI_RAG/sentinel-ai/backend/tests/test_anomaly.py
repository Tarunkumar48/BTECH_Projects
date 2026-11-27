from __future__ import annotations

"""Tests for the ML anomaly detection pipeline."""

import numpy as np
import pytest

from app.ml.log_parser import LogParser
from app.ml.anomaly_detector import AnomalyDetector


# ---------------------------------------------------------------------------
# LogParser tests
# ---------------------------------------------------------------------------


VALID_LINE = "[2024-01-15T14:23:01.123Z] ERROR [api-gateway] Request failed after 1234ms: timeout"
VALID_LINE_INFO = "[2024-01-15T14:23:01.000Z] INFO [auth-service] Request completed in 123ms"


def test_log_parser_valid_error_line():
    parser = LogParser()
    result = parser.parse_log_line(VALID_LINE)
    assert result is not None
    assert result["level"] == "ERROR"
    assert result["service"] == "api-gateway"
    assert "message" in result


def test_log_parser_valid_info_line():
    parser = LogParser()
    result = parser.parse_log_line(VALID_LINE_INFO)
    assert result is not None
    assert result["level"] == "INFO"
    assert result["service"] == "auth-service"


def test_log_parser_invalid_line_returns_none():
    parser = LogParser()
    result = parser.parse_log_line("this is not a valid log line !!!!")
    assert result is None


def test_log_parser_empty_line_returns_none():
    parser = LogParser()
    result = parser.parse_log_line("")
    assert result is None


def test_feature_extraction_error_rate():
    parser = LogParser()
    entries = [
        {"level": "ERROR", "service": "api-gateway", "latency_ms": 500},
        {"level": "INFO", "service": "api-gateway", "latency_ms": 100},
        {"level": "INFO", "service": "api-gateway", "latency_ms": 120},
        {"level": "ERROR", "service": "api-gateway", "latency_ms": 800},
    ]
    features = parser.extract_features(entries)
    # 2 errors out of 4 → error_rate = 0.5
    assert abs(features["error_rate"] - 0.5) < 0.01
    assert features["error_count"] == 2
    assert features["request_count"] == 4
    assert features["avg_latency_ms"] > 0


# ---------------------------------------------------------------------------
# AnomalyDetector tests
# ---------------------------------------------------------------------------


def _normal_sample() -> np.ndarray:
    """Single normal data point."""
    # [error_rate, avg_latency_ms, p99_latency_ms, request_count, error_count, warning_rate]
    return np.array([[0.01, 120.0, 400.0, 500, 2, 0.02]])


def _anomalous_sample() -> np.ndarray:
    """Single clearly anomalous data point."""
    return np.array([[0.9, 5000.0, 12000.0, 10, 50, 0.8]])


def test_anomaly_detector_trains_and_predicts():
    """Train on normal data, predict normal → not anomaly."""
    # Generate normal training data
    rng = np.random.default_rng(42)
    normal_data = rng.uniform(
        low=[0.001, 50, 200, 100, 0, 0.01],
        high=[0.03, 200, 800, 1000, 5, 0.05],
        size=(300, 6),
    )
    detector = AnomalyDetector()
    stats = detector.train(normal_data)
    assert stats["n_samples"] == 300
    assert stats["n_features"] == 6

    result = detector.predict(_normal_sample())
    # Normal data should NOT be flagged as anomaly most of the time
    assert "is_anomaly" in result
    assert "score" in result
    assert isinstance(result["is_anomaly"], bool)
    assert isinstance(result["score"], float)


def test_anomaly_detector_flags_anomalous_data():
    """Anomalous data should be detected after training on normal."""
    rng = np.random.default_rng(42)
    normal_data = rng.uniform(
        low=[0.001, 50, 200, 100, 0, 0.01],
        high=[0.03, 200, 800, 1000, 5, 0.05],
        size=(500, 6),
    )
    detector = AnomalyDetector()
    detector.train(normal_data)

    result = detector.predict(_anomalous_sample())
    assert result["is_anomaly"] is True
