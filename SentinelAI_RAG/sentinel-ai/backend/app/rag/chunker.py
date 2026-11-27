"""SentinelAI — Recursive text chunker for RAG document ingestion."""
from __future__ import annotations

import re


class RecursiveTextChunker:
    """Splits documents into overlapping chunks for embedding.

    The splitting strategy is hierarchical:
      1. Split by double-newline (paragraphs).
      2. If a segment still exceeds *chunk_size*, split by sentence boundary (`. `).
      3. If a sentence still exceeds *chunk_size*, split by character boundary.

    Adjacent small segments are merged until they approach *chunk_size*.
    Consecutive chunks share *chunk_overlap* characters for context continuity.
    """

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _split_by_paragraphs(text: str) -> list[str]:
        """Split on blank lines (double newline)."""
        parts = re.split(r"\n\s*\n", text)
        return [p.strip() for p in parts if p.strip()]

    @staticmethod
    def _split_by_sentences(text: str) -> list[str]:
        """Split on sentence-ending punctuation followed by a space."""
        parts = re.split(r"(?<=[.!?])\s+", text)
        return [p.strip() for p in parts if p.strip()]

    def _split_by_characters(self, text: str) -> list[str]:
        """Hard-split into *chunk_size* character segments."""
        chunks: list[str] = []
        for i in range(0, len(text), self.chunk_size):
            segment = text[i : i + self.chunk_size].strip()
            if segment:
                chunks.append(segment)
        return chunks

    def _recursive_split(self, text: str) -> list[str]:
        """Recursively split *text* until every piece fits in *chunk_size*."""
        if len(text) <= self.chunk_size:
            return [text] if text.strip() else []

        # Level 1 — paragraphs
        parts = self._split_by_paragraphs(text)
        if len(parts) == 1:
            # Level 2 — sentences
            parts = self._split_by_sentences(text)
            if len(parts) == 1:
                # Level 3 — characters
                return self._split_by_characters(text)

        result: list[str] = []
        for part in parts:
            if len(part) <= self.chunk_size:
                result.append(part)
            else:
                result.extend(self._recursive_split(part))
        return result

    def _merge_small_chunks(self, segments: list[str]) -> list[str]:
        """Merge adjacent small segments so chunks approach *chunk_size*."""
        if not segments:
            return []

        merged: list[str] = []
        buffer = segments[0]

        for segment in segments[1:]:
            candidate = buffer + "\n\n" + segment
            if len(candidate) <= self.chunk_size:
                buffer = candidate
            else:
                merged.append(buffer)
                buffer = segment
        merged.append(buffer)
        return merged

    def _apply_overlap(self, chunks: list[str]) -> list[str]:
        """Prepend *chunk_overlap* trailing characters from the previous chunk."""
        if self.chunk_overlap <= 0 or len(chunks) <= 1:
            return chunks

        overlapped: list[str] = [chunks[0]]
        for i in range(1, len(chunks)):
            prev_tail = chunks[i - 1][-self.chunk_overlap :]
            overlapped.append(prev_tail + chunks[i])
        return overlapped

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def chunk_text(self, text: str) -> list[str]:
        """Split *text* into overlapping chunks.

        Returns a list of chunk strings ready for embedding.
        """
        if not text or not text.strip():
            return []

        segments = self._recursive_split(text.strip())
        merged = self._merge_small_chunks(segments)
        return self._apply_overlap(merged)

    def chunk_document(
        self,
        title: str,
        content: str,
        metadata: dict | None = None,
    ) -> list[dict]:
        """Chunk a document and attach metadata to each chunk.

        Returns a list of dicts::

            {"text": "...", "metadata": {"title": title, "chunk_index": i, ...}}
        """
        chunks = self.chunk_text(content)
        base_meta = metadata.copy() if metadata else {}
        base_meta["title"] = title
        base_meta["total_chunks"] = len(chunks)

        results: list[dict] = []
        for idx, chunk in enumerate(chunks):
            meta = base_meta.copy()
            meta["chunk_index"] = idx
            results.append({"text": chunk, "metadata": meta})
        return results
