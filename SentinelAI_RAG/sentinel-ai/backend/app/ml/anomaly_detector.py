"""SentinelAI — Isolation Forest anomaly detector for service metrics."""
from __future__ import annotations

import numpy as np
import joblib
from pathlib import Path
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


class AnomalyDetector:
    """Isolation-Forest-based anomaly detector for service health metrics.

    Features (in order):
        ``error_rate``, ``avg_latency_ms``, ``p99_latency_ms``,
        ``request_count``, ``error_count``, ``warning_rate``

    The model is persisted to disk so that it survives restarts.
    """

    FEATURE_NAMES: list[str] = [
        "error_rate",
        "avg_latency_ms",
        "p99_latency_ms",
        "request_count",
        "error_count",
        "warning_rate",
    ]

    MODEL_PATH: Path = (
        Path(__file__).resolve().parent.parent.parent / "data" / "models" / "anomaly_model.joblib"
    )
    SCALER_PATH: Path = (
        Path(__file__).resolve().parent.parent.parent / "data" / "models" / "anomaly_scaler.joblib"
    )

    def __init__(self) -> None:
        self.model: IsolationForest | None = None
        self.scaler: StandardScaler | None = None
        self._load_model()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load_model(self) -> None:
        """Try to load a pre-trained model and scaler from disk."""
        try:
            if self.MODEL_PATH.exists() and self.SCALER_PATH.exists():
                self.model = joblib.load(self.MODEL_PATH)
                self.scaler = joblib.load(self.SCALER_PATH)
        except Exception:
            self.model = None
            self.scaler = None

    def save_model(self) -> None:
        """Persist the model and scaler to disk."""
        if self.model is None or self.scaler is None:
            raise RuntimeError("No trained model to save.")

        self.MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.model, self.MODEL_PATH)
        joblib.dump(self.scaler, self.SCALER_PATH)

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------

    def train(self, normal_data: np.ndarray) -> dict:
        """Train the Isolation Forest on *normal_data* (non-anomalous).

        Parameters
        ----------
        normal_data:
            2-D array of shape ``(n_samples, 6)`` matching
            :attr:`FEATURE_NAMES`.

        Returns
        -------
        dict with training stats: ``n_samples``, ``n_features``,
        ``contamination``.
        """
        if normal_data.ndim != 2 or normal_data.shape[1] != len(self.FEATURE_NAMES):
            raise ValueError(
                f"Expected shape (n, {len(self.FEATURE_NAMES)}), "
                f"got {normal_data.shape}"
            )

        self.scaler = StandardScaler()
        scaled = self.scaler.fit_transform(normal_data)

        self.model = IsolationForest(
            contamination=0.05,
            random_state=42,
            n_estimators=100,
        )
        self.model.fit(scaled)

        return {
            "n_samples": int(normal_data.shape[0]),
            "n_features": int(normal_data.shape[1]),
            "contamination": 0.05,
        }

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict(self, features: np.ndarray) -> dict:
        """Score a single observation (or batch).

        Parameters
        ----------
        features:
            2-D array of shape ``(1, 6)`` or ``(n, 6)``.

        Returns
        -------
        dict with keys ``is_anomaly`` (bool), ``score`` (float — lower /
        more negative = more anomalous), and ``details`` (human-readable
        string).
        """
        if self.model is None or self.scaler is None:
            raise RuntimeError(
                "Model not trained. Call train() or ensure a saved model exists."
            )

        if features.ndim == 1:
            features = features.reshape(1, -1)

        scaled = self.scaler.transform(features)

        raw_scores = self.model.decision_function(scaled)
        predictions = self.model.predict(scaled)

        # Return result for the first sample (single prediction API)
        score = float(raw_scores[0])
        is_anomaly = bool(predictions[0] == -1)

        if is_anomaly:
            detail = f"ANOMALY detected (score={score:.4f}). Metrics deviate significantly from normal baseline."
        else:
            detail = f"Normal (score={score:.4f}). Metrics within expected operating range."

        return {
            "is_anomaly": is_anomaly,
            "score": score,
            "details": detail,
        }


_DEFAULT_DETECTOR: AnomalyDetector | None = None


def get_detector() -> AnomalyDetector:
    """Return a shared AnomalyDetector instance, training on normal baseline if needed."""
    global _DEFAULT_DETECTOR
    if _DEFAULT_DETECTOR is None:
        _DEFAULT_DETECTOR = AnomalyDetector()
        if _DEFAULT_DETECTOR.model is None:
            from app.ml.trainer import generate_normal_data

            _DEFAULT_DETECTOR.train(generate_normal_data(500))
    return _DEFAULT_DETECTOR


def score_logs(log_lines: list[str]) -> dict:
    """Parse raw log lines into features and score them with the Isolation Forest model."""
    from app.ml.log_parser import LogParser

    parser = LogParser()
    parsed = [entry for line in log_lines if (entry := parser.parse_log_line(line)) is not None]
    features_dict = parser.extract_features(parsed, window_minutes=0)

    vector = np.array(
        [[
            float(features_dict["error_rate"]),
            float(features_dict["avg_latency_ms"]),
            float(features_dict["p99_latency_ms"]),
            float(features_dict["request_count"]),
            float(features_dict["error_count"]),
            float(features_dict["warning_rate"]),
        ]],
        dtype=float,
    )

    detector = get_detector()
    prediction = detector.predict(vector)
    return {
        **prediction,
        "parsed_lines": len(parsed),
        "features": features_dict,
    }


def detect_anomalies(metric_name: str, values: list[float]) -> list[dict]:
    """Score a univariate metric series using an Isolation Forest + threshold check."""
    if not values:
        return []

    thresholds: dict[str, dict[str, float]] = {
        "cpu_usage_percent": {"warning": 80.0, "critical": 95.0},
        "memory_usage_percent": {"warning": 85.0, "critical": 95.0},
        "request_latency_ms": {"warning": 500.0, "critical": 2000.0},
        "error_rate_percent": {"warning": 5.0, "critical": 10.0},
        "active_connections": {"warning": 400.0, "critical": 800.0},
    }
    bound = thresholds.get(metric_name)

    arr = np.asarray(values, dtype=float).reshape(-1, 1)
    preds = None
    scores = None
    if len(values) >= 5:
        iso = IsolationForest(contamination=0.1, random_state=42, n_estimators=50)
        preds = iso.fit_predict(arr)
        scores = iso.decision_function(arr)

    mean_val = float(np.mean(arr))
    std_val = float(np.std(arr))
    anomalies: list[dict] = []

    for idx, val in enumerate(values):
        reasons: list[str] = []
        if bound:
            if val >= bound["critical"]:
                reasons.append(f"exceeds critical threshold ({bound['critical']})")
            elif val >= bound["warning"]:
                reasons.append(f"exceeds warning threshold ({bound['warning']})")

        if preds is not None and scores is not None and preds[idx] == -1:
            if not bound or val >= bound["warning"]:
                reasons.append(f"IsolationForest outlier (score={scores[idx]:.4f})")

        if reasons:
            anomalies.append({
                "value": round(float(val), 2),
                "mean": round(mean_val, 2),
                "stdev": round(std_val, 2),
                "reasons": reasons,
            })

    return anomalies
