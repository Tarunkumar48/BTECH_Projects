"""SentinelAI — Synthetic data generation and anomaly-model training script."""
from __future__ import annotations

import numpy as np

from app.ml.anomaly_detector import AnomalyDetector


def generate_normal_data(n_samples: int = 1000, seed: int = 42) -> np.ndarray:
    """Generate synthetic *normal* (non-anomalous) service metrics.

    Feature order matches :attr:`AnomalyDetector.FEATURE_NAMES`::

        [error_rate, avg_latency_ms, p99_latency_ms,
         request_count, error_count, warning_rate]

    Normal operating ranges
    -----------------------
    - error_rate        : 0.001 – 0.03
    - avg_latency_ms    : 50 – 200
    - p99_latency_ms    : 200 – 800
    - request_count     : 100 – 1000
    - error_count       : 0 – 5
    - warning_rate      : 0.01 – 0.05
    """
    rng = np.random.default_rng(seed)

    error_rate = rng.uniform(0.001, 0.03, n_samples)
    avg_latency = rng.uniform(50, 200, n_samples)
    p99_latency = rng.uniform(200, 800, n_samples)
    request_count = rng.uniform(100, 1000, n_samples)
    error_count = rng.integers(0, 6, n_samples).astype(float)
    warning_rate = rng.uniform(0.01, 0.05, n_samples)

    return np.column_stack(
        [error_rate, avg_latency, p99_latency, request_count, error_count, warning_rate]
    )


def generate_anomalous_data(n_samples: int = 50, seed: int = 99) -> np.ndarray:
    """Generate synthetic *anomalous* service metrics for testing.

    Values are intentionally far outside normal ranges.
    """
    rng = np.random.default_rng(seed)

    error_rate = rng.uniform(0.2, 0.9, n_samples)
    avg_latency = rng.uniform(2000, 10000, n_samples)
    p99_latency = rng.uniform(5000, 30000, n_samples)
    request_count = rng.uniform(10, 50, n_samples)  # suspiciously low
    error_count = rng.integers(50, 500, n_samples).astype(float)
    warning_rate = rng.uniform(0.3, 0.8, n_samples)

    return np.column_stack(
        [error_rate, avg_latency, p99_latency, request_count, error_count, warning_rate]
    )


def train_and_save() -> None:
    """Train the anomaly model on synthetic normal data, save to disk,
    then verify detection on anomalous samples."""
    print("Generating 1 000 normal training samples …")
    normal = generate_normal_data(1000)

    detector = AnomalyDetector()
    stats = detector.train(normal)
    detector.save_model()
    print(f"Model trained and saved: {stats}")

    # Verification pass
    print("\nVerifying with anomalous test data:")
    anomalous = generate_anomalous_data(50)
    detected = 0
    for i in range(min(5, len(anomalous))):
        result = detector.predict(anomalous[i : i + 1])
        flag = "✓ ANOMALY" if result["is_anomaly"] else "✗ missed"
        print(f"  Sample {i + 1}: {flag}  score={result['score']:.4f}")
        if result["is_anomaly"]:
            detected += 1

    print(f"\nDetection rate on first 5 anomalous samples: {detected}/5")

    # Quick sanity check on normal data
    print("\nSanity check on normal data:")
    normal_test = generate_normal_data(20, seed=123)
    false_positives = 0
    for i in range(5):
        result = detector.predict(normal_test[i : i + 1])
        flag = "✗ false positive" if result["is_anomaly"] else "✓ normal"
        print(f"  Sample {i + 1}: {flag}  score={result['score']:.4f}")
        if result["is_anomaly"]:
            false_positives += 1

    print(f"\nFalse positive rate on first 5 normal samples: {false_positives}/5")


if __name__ == "__main__":
    train_and_save()
