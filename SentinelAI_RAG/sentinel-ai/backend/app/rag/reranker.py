"""SentinelAI — Lightweight keyword-based reranker for retrieved chunks."""
from __future__ import annotations

import re
from collections import Counter


class SimpleReranker:
    """Reranks retrieved results using keyword overlap and position weighting.

    Scoring components (all in [0, 1]):
      1. **Keyword overlap** — Jaccard similarity between tokenised query and
         chunk text.  Weight: 0.6
      2. **Retrieval rank bonus** — earlier results get a small boost that
         decays linearly.  Weight: 0.2
      3. **Title match bonus** — fraction of query tokens found in the source
         document title.  Weight: 0.2
    """

    _TOKEN_RE = re.compile(r"[a-z0-9]+")

    WEIGHT_KEYWORD: float = 0.6
    WEIGHT_RANK: float = 0.2
    WEIGHT_TITLE: float = 0.2

    # ------------------------------------------------------------------
    # Tokenisation
    # ------------------------------------------------------------------

    @classmethod
    def _tokenise(cls, text: str) -> set[str]:
        """Lowercase text and extract alphanumeric tokens."""
        return set(cls._TOKEN_RE.findall(text.lower()))

    # ------------------------------------------------------------------
    # Scoring helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _jaccard(a: set[str], b: set[str]) -> float:
        """Jaccard similarity coefficient."""
        if not a or not b:
            return 0.0
        intersection = a & b
        union = a | b
        return len(intersection) / len(union)

    @staticmethod
    def _rank_score(rank: int, total: int) -> float:
        """Linear decay: rank 0 → 1.0, last rank → ~0."""
        if total <= 1:
            return 1.0
        return 1.0 - (rank / (total - 1))

    @classmethod
    def _title_overlap(cls, query_tokens: set[str], title: str) -> float:
        """Fraction of query tokens found in the title."""
        if not query_tokens or not title:
            return 0.0
        title_tokens = cls._tokenise(title)
        if not title_tokens:
            return 0.0
        matches = query_tokens & title_tokens
        return len(matches) / len(query_tokens)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def rerank(
        self,
        query: str,
        results: list[dict],
        top_k: int = 3,
    ) -> list[dict]:
        """Rerank *results* by combined relevance score.

        Each element of *results* must contain at least ``text``; an optional
        ``metadata`` dict may hold a ``title`` key used for title-match scoring.

        Returns the top *top_k* results sorted descending by score, each
        augmented with a ``rerank_score`` key.
        """
        if not results:
            return []

        query_tokens = self._tokenise(query)
        total = len(results)
        scored: list[dict] = []

        for rank, result in enumerate(results):
            chunk_tokens = self._tokenise(result.get("text", ""))
            keyword_score = self._jaccard(query_tokens, chunk_tokens)

            rank_bonus = self._rank_score(rank, total)

            title = (result.get("metadata") or {}).get("title", "")
            title_score = self._title_overlap(query_tokens, title)

            combined = (
                self.WEIGHT_KEYWORD * keyword_score
                + self.WEIGHT_RANK * rank_bonus
                + self.WEIGHT_TITLE * title_score
            )

            entry = dict(result)
            entry["rerank_score"] = round(combined, 6)
            scored.append(entry)

        scored.sort(key=lambda x: x["rerank_score"], reverse=True)
        return scored[:top_k]
