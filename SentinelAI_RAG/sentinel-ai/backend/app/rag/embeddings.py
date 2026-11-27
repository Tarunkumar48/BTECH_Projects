"""SentinelAI — Embedding service with pure-REST Gemini API and TF-IDF fallback."""
from __future__ import annotations

import os
from typing import Any

import httpx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


_PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "your_key_here", "changeme"}


class EmbeddingService:
    """Generates embeddings using the Gemini REST API or an offline TF-IDF fallback.

    Uses ``httpx`` directly against Google's REST endpoint (avoiding gRPC C-extension
    DLL blocks on Windows) with ``models/gemini-embedding-001``. Falls back smoothly to
    ``TfidfVectorizer`` when no API key is configured or if an API call fails.
    """

    _BASE_VOCAB: list[str] = [
        "error cpu memory disk latency request timeout service failure incident",
        "database connection pool query replication lag slow response time",
        "kubernetes pod container restart crash loop back off deployment",
        "api endpoint response status code rate limit throttle retry",
        "network packet loss dns resolution firewall proxy load balancer",
        "log warning critical alert monitor metric threshold dashboard",
        "deploy rollback canary blue green pipeline ci cd artifact",
        "cache redis eviction hit miss expiration ttl invalidation",
        "certificate tls ssl expiry handshake trust chain renewal",
        "authentication authorization token jwt session oauth permission denied",
        "disk space usage inode log rotation cleanup archive storage",
        "memory leak heap garbage collection oom kill swap pressure",
        "high cpu usage process thread runaway infinite loop profiling",
        "scaling autoscale horizontal vertical replica capacity planning",
        "incident runbook remediation diagnosis root cause postmortem",
    ]

    _TFIDF_DIM: int = 128
    _EMBED_MODEL: str = "models/gemini-embedding-001"
    _BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str = "") -> None:
        raw_key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
        if raw_key in _PLACEHOLDER_KEYS:
            raw_key = ""
        self._api_key: str = raw_key
        self._tfidf: TfidfVectorizer | None = None
        self._init_tfidf()

    def _init_tfidf(self) -> None:
        """Fit a TF-IDF vectorizer on the base vocabulary as an offline fallback."""
        self._tfidf = TfidfVectorizer(
            max_features=self._TFIDF_DIM,
            stop_words="english",
            sublinear_tf=True,
        )
        self._tfidf.fit(self._BASE_VOCAB)

    def _tfidf_embed(self, text: str) -> list[float]:
        """Return a dense vector from the TF-IDF model."""
        assert self._tfidf is not None
        sparse = self._tfidf.transform([text])
        dense = np.asarray(sparse.todense()).flatten().tolist()
        if len(dense) < self._TFIDF_DIM:
            dense.extend([0.0] * (self._TFIDF_DIM - len(dense)))
        return dense[: self._TFIDF_DIM]

    def _gemini_embed(self, text: str) -> list[float]:
        """Call Gemini REST embedContent endpoint using header-based auth."""
        url = f"{self._BASE_URL}/{self._EMBED_MODEL}:embedContent"
        payload = {
            "model": self._EMBED_MODEL,
            "content": {"parts": [{"text": text}]},
        }
        resp = httpx.post(
            url,
            headers={"x-goog-api-key": self._api_key},
            json=payload,
            timeout=15.0,
        )
        resp.raise_for_status()
        values = resp.json().get("embedding", {}).get("values", [])
        if not values:
            raise ValueError("Empty embedding values returned from Gemini API")
        return [float(v) for v in values]

    def _gemini_embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Batch-embed texts using Gemini REST batchEmbedContents endpoint."""
        if not texts:
            return []
        url = f"{self._BASE_URL}/{self._EMBED_MODEL}:batchEmbedContents"
        requests_payload = [
            {
                "model": self._EMBED_MODEL,
                "content": {"parts": [{"text": t}]},
            }
            for t in texts
        ]
        resp = httpx.post(
            url,
            headers={"x-goog-api-key": self._api_key},
            json={"requests": requests_payload},
            timeout=25.0,
        )
        resp.raise_for_status()
        embeddings = resp.json().get("embeddings", [])
        if len(embeddings) != len(texts):
            raise ValueError("Batch embedding count mismatch")
        return [[float(v) for v in item["values"]] for item in embeddings]

    @property
    def is_using_gemini(self) -> bool:
        """Return *True* if an API key is configured for Gemini REST embeddings."""
        return bool(self._api_key)

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text string and return a list of floats."""
        if self._api_key:
            try:
                return self._gemini_embed(text)
            except Exception:
                pass
        return self._tfidf_embed(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts and return a list of embedding vectors."""
        if self._api_key and texts:
            try:
                return self._gemini_embed_batch(texts)
            except Exception:
                pass
        return [self._tfidf_embed(t) for t in texts]
