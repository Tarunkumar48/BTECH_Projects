"""SentinelAI — Structured log parser and feature extractor."""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timedelta
from typing import Any


class LogParser:
    """Parses structured and semi-structured log lines into feature dicts.

    Expected format::

        [2024-06-15T10:32:01.123Z] ERROR [payment-service] Connection refused on port 5432

    Latency is extracted from the message body when present, e.g.
    ``responded in 234ms`` or ``latency=512ms``.
    """

    LOG_PATTERN: re.Pattern[str] = re.compile(
        r"^\[(?P<timestamp>[\d\-T:\.Z]+)\]\s+"
        r"(?P<level>\w+)\s+"
        r"\[(?P<service>[\w\-]+)\]\s+"
        r"(?P<message>.+)$"
    )

    LATENCY_PATTERN: re.Pattern[str] = re.compile(
        r"(?:in|latency[=: ])\s*(?P<latency>\d+(?:\.\d+)?)\s*ms",
        re.IGNORECASE,
    )

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    def parse_log_line(self, line: str) -> dict[str, Any] | None:
        """Parse a single log line.

        Returns a dict with keys ``timestamp``, ``level``, ``service``,
        ``message``, and ``latency_ms`` (float | None), or ``None`` for
        malformed / empty lines.
        """
        if not line or not line.strip():
            return None

        match = self.LOG_PATTERN.match(line.strip())
        if match is None:
            return None

        groups = match.groupdict()

        # Parse timestamp
        raw_ts = groups["timestamp"]
        try:
            ts = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        except ValueError:
            ts = None

        # Extract latency from message
        latency_ms: float | None = None
        lat_match = self.LATENCY_PATTERN.search(groups["message"])
        if lat_match:
            latency_ms = float(lat_match.group("latency"))

        return {
            "timestamp": ts,
            "level": groups["level"].upper(),
            "service": groups["service"],
            "message": groups["message"],
            "latency_ms": latency_ms,
        }

    # ------------------------------------------------------------------
    # Feature extraction
    # ------------------------------------------------------------------

    def extract_features(
        self,
        log_entries: list[dict[str, Any]],
        window_minutes: int = 5,
    ) -> dict[str, Any]:
        """Extract ML features from a window of parsed log entries.

        Parameters
        ----------
        log_entries:
            List of dicts as returned by :meth:`parse_log_line`.
        window_minutes:
            Only entries within the last *window_minutes* are considered
            (relative to the latest timestamp found).  Pass 0 to include
            all entries.

        Returns
        -------
        dict with keys:
            ``error_rate``, ``avg_latency_ms``, ``p99_latency_ms``,
            ``request_count``, ``error_count``, ``unique_errors``,
            ``warning_rate``
        """
        if not log_entries:
            return self._empty_features()

        # Filter to window
        entries = self._filter_window(log_entries, window_minutes)
        if not entries:
            return self._empty_features()

        total = len(entries)

        levels = Counter(e.get("level", "") for e in entries)
        error_count = levels.get("ERROR", 0) + levels.get("CRITICAL", 0) + levels.get("FATAL", 0)
        warning_count = levels.get("WARNING", 0) + levels.get("WARN", 0)

        error_rate = error_count / total if total else 0.0
        warning_rate = warning_count / total if total else 0.0

        # Unique error messages
        error_messages = {e.get("message", "") for e in entries if e.get("level") in ("ERROR", "CRITICAL", "FATAL")}

        # Latency stats
        latencies = [e.get("latency_ms") for e in entries if e.get("latency_ms") is not None]
        if latencies:
            latencies_sorted = sorted(latencies)
            avg_latency = sum(latencies) / len(latencies)
            p99_index = max(0, int(len(latencies_sorted) * 0.99) - 1)
            p99_latency = latencies_sorted[p99_index]
        else:
            avg_latency = 0.0
            p99_latency = 0.0

        return {
            "error_rate": round(error_rate, 6),
            "avg_latency_ms": round(avg_latency, 2),
            "p99_latency_ms": round(p99_latency, 2),
            "request_count": total,
            "error_count": error_count,
            "unique_errors": len(error_messages),
            "warning_rate": round(warning_rate, 6),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _empty_features() -> dict[str, Any]:
        return {
            "error_rate": 0.0,
            "avg_latency_ms": 0.0,
            "p99_latency_ms": 0.0,
            "request_count": 0,
            "error_count": 0,
            "unique_errors": 0,
            "warning_rate": 0.0,
        }

    @staticmethod
    def _filter_window(
        entries: list[dict[str, Any]],
        window_minutes: int,
    ) -> list[dict[str, Any]]:
        """Return only entries within the last *window_minutes*."""
        if window_minutes <= 0:
            return entries

        timestamps = [e["timestamp"] for e in entries if e.get("timestamp") is not None]
        if not timestamps:
            return entries

        latest = max(timestamps)
        cutoff = latest - timedelta(minutes=window_minutes)
        return [
            e for e in entries
            if e.get("timestamp") is None or e["timestamp"] >= cutoff
        ]
