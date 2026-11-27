"""SentinelAI — Main RAG orchestration engine."""
from __future__ import annotations

import asyncio as _asyncio
import os
import uuid as _uuid

import httpx

from app.rag.chunker import RecursiveTextChunker
from app.rag.embeddings import EmbeddingService
from app.rag.reranker import SimpleReranker
from app.rag.retriever import ChromaRetriever


_SYSTEM_PROMPT = (
    "You are SentinelAI, an expert DevOps incident response assistant. "
    "Based on the provided runbook excerpts and incident details, provide:\n"
    "1. Root cause analysis\n"
    "2. Step-by-step diagnosis\n"
    "3. Recommended remediation actions\n"
    "Be concise and actionable. Cite which runbook sections informed your analysis."
)

_PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "your_key_here", "changeme"}
_GEMINI_REST_BASE = "https://generativelanguage.googleapis.com/v1beta"
_MODEL_FALLBACK_CHAIN = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-flash-latest",
    "gemini-3.5-flash",
]


class RAGEngine:
    """End-to-end Retrieval-Augmented Generation engine.

    Lifecycle: ``ingest_runbook`` → ``query`` / ``diagnose_incident``.
    Uses pure-REST Gemini calls (avoiding gRPC C-extension blocks on Windows)
    with multi-model fallback and offline runbook synthesis fallback.
    """

    _instance: RAGEngine | None = None

    @classmethod
    def get_instance(cls) -> RAGEngine:
        """Return (or create) the singleton engine instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton — primarily for testing."""
        cls._instance = None

    def __init__(self) -> None:
        from app.config import settings

        raw_key = (settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY", "")).strip()
        if raw_key in _PLACEHOLDER_KEYS:
            raw_key = ""
        self._api_key = raw_key
        self._model_name = settings.GEMINI_MODEL or "gemini-3.5-flash-lite"
        persist_dir = settings.CHROMA_PERSIST_DIR or os.environ.get("CHROMA_PERSIST_DIR", "./chroma_data")

        self.chunker = RecursiveTextChunker(chunk_size=500, chunk_overlap=50)
        self.embeddings = EmbeddingService(api_key=self._api_key)
        self.retriever = ChromaRetriever(
            persist_dir=persist_dir,
            collection_name="runbooks",
            embedding_service=self.embeddings,
        )
        self.reranker = SimpleReranker()

    def _generate_with_gemini(self, prompt: str) -> str:
        """Call Gemini REST generateContent with automatic model fallback on 503/404."""
        if not self._api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured")

        candidates = list(dict.fromkeys([self._model_name, *_MODEL_FALLBACK_CHAIN]))
        last_err: Exception | None = None

        for model_name in candidates:
            url = f"{_GEMINI_REST_BASE}/models/{model_name}:generateContent"
            payload = {"contents": [{"parts": [{"text": prompt}]}]}
            try:
                resp = httpx.post(
                    url,
                    headers={"x-goog-api-key": self._api_key},
                    json=payload,
                    timeout=25.0,
                )
                if resp.status_code in (404, 429, 503):
                    last_err = RuntimeError(f"{model_name} HTTP {resp.status_code}")
                    continue
                resp.raise_for_status()
                data = resp.json()
                parts = data["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts).strip()
                if text:
                    self._model_name = model_name
                    return text
            except Exception as exc:
                last_err = exc
                continue

        raise RuntimeError(f"All Gemini models unavailable ({last_err})")

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def ingest_runbook(
        self,
        title: str,
        content: str,
        runbook_id: str,
        category: str = "general",
    ) -> int:
        """Chunk and index a runbook.  Returns the number of chunks created."""
        chunks = self.chunker.chunk_document(
            title=title,
            content=content,
            metadata={"runbook_id": runbook_id, "category": category},
        )

        docs: list[dict] = []
        for chunk in chunks:
            docs.append(
                {
                    "id": f"{runbook_id}_chunk_{chunk['metadata']['chunk_index']}",
                    "text": chunk["text"],
                    "metadata": chunk["metadata"],
                }
            )

        self.retriever.add_documents(docs)
        return len(docs)

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def query(self, question: str, top_k: int = 3) -> dict:
        """Answer *question* using RAG.

        Returns::

            {"answer": str, "sources": [{"title": str, "text": str, "score": float}]}
        """
        # 1. Retrieve
        raw_results = self.retriever.search(query_text=question, top_k=top_k * 2)

        # 2. Rerank
        ranked = self.reranker.rerank(query=question, results=raw_results, top_k=top_k)

        sources = [
            {
                "title": r.get("metadata", {}).get("title", "Unknown"),
                "text": r["text"],
                "score": r.get("rerank_score", r.get("score", 0.0)),
            }
            for r in ranked
        ]

        # 3. Generate answer via Gemini REST API
        if self._api_key:
            if ranked:
                context = "\n\n---\n\n".join(
                    f"[{s['title']}]\n{s['text']}" for s in sources
                )
                prompt = (
                    "You are SentinelAI, an expert DevOps & SRE assistant.\n"
                    "Answer the user's question directly and concisely. Use the retrieved internal runbook "
                    "excerpts below whenever relevant and cite their titles; if the question is a general "
                    "DevOps/SRE topic not covered in the excerpts, answer accurately using your engineering "
                    "knowledge and briefly mention it was not in the local runbooks.\n\n"
                    f"### Retrieved Runbook Excerpts\n{context}\n\n"
                    f"### User Question\n{question}"
                )
            else:
                prompt = (
                    "You are SentinelAI, an expert DevOps & SRE assistant. "
                    "No internal runbooks are currently indexed. Answer the user's DevOps question concisely "
                    "and accurately.\n\n"
                    f"### User Question\n{question}"
                )
            try:
                answer = self._generate_with_gemini(prompt)
                return {"answer": answer, "sources": sources}
            except Exception as exc:
                if sources:
                    combined = "\n\n".join(s["text"] for s in sources)
                    return {
                        "answer": f"[Offline Runbook Synthesis — Gemini fallback: {exc}]\n\n{combined}",
                        "sources": sources,
                    }
                return {
                    "answer": f"Gemini API unavailable ({exc}) and no local runbooks are indexed.",
                    "sources": [],
                }

        # Fallback — no LLM available
        if sources:
            combined = "\n\n".join(s["text"] for s in sources)
            return {"answer": combined, "sources": sources}

        return {"answer": "No relevant runbooks found.", "sources": []}

    # ------------------------------------------------------------------
    # Incident diagnosis
    # ------------------------------------------------------------------

    def diagnose_incident(
        self,
        title: str,
        description: str,
        logs: str = "",
    ) -> dict:
        """Diagnose an incident using RAG over indexed runbooks.

        Returns::

            {
                "diagnosis": str,
                "sources": [...],
                "suggested_actions": [str, ...],
            }
        """
        diagnosis_query = (
            f"Incident: {title}\n"
            f"Description: {description}\n"
        )
        if logs:
            diagnosis_query += f"Recent logs:\n{logs}\n"
        diagnosis_query += (
            "What is the likely root cause and what remediation steps should be taken?"
        )

        # RAG lookup
        raw_results = self.retriever.search(query_text=diagnosis_query, top_k=10)
        ranked = self.reranker.rerank(query=diagnosis_query, results=raw_results, top_k=5)

        sources = [
            {
                "title": r.get("metadata", {}).get("title", "Unknown"),
                "text": r["text"],
                "score": r.get("rerank_score", r.get("score", 0.0)),
            }
            for r in ranked
        ]

        # Generate diagnosis with Gemini REST API
        if self._api_key and ranked:
            context = "\n\n---\n\n".join(
                f"[{s['title']}]\n{s['text']}" for s in sources
            )
            prompt = (
                f"{_SYSTEM_PROMPT}\n\n"
                f"### Relevant Runbook Excerpts\n{context}\n\n"
                f"### Incident Details\n"
                f"**Title:** {title}\n"
                f"**Description:** {description}\n"
            )
            if logs:
                prompt += f"**Logs:**\n```\n{logs}\n```\n"
            prompt += (
                "\nProvide:\n"
                "1. Root cause analysis\n"
                "2. Step-by-step diagnosis\n"
                "3. Specific remediation actions as a numbered list\n"
            )
            try:
                answer_text = self._generate_with_gemini(prompt)

                # Extract actions (lines that look like numbered steps)
                actions: list[str] = []
                for line in answer_text.splitlines():
                    stripped = line.strip()
                    if stripped and stripped[0].isdigit() and "." in stripped[:4]:
                        actions.append(stripped)

                return {
                    "diagnosis": answer_text,
                    "sources": sources,
                    "suggested_actions": actions or ["Review the diagnosis above for specific steps."],
                }
            except Exception:
                pass  # fall through to offline fallback

        # Fallback
        if sources:
            combined = "\n\n".join(s["text"] for s in sources)
            actions = [
                "Review the matched runbook excerpts below.",
                "Follow the diagnosis and resolution steps in the referenced runbooks.",
                "Escalate if the issue persists after initial remediation.",
            ]
            return {
                "diagnosis": combined,
                "sources": sources,
                "suggested_actions": actions,
            }

        return {
            "diagnosis": "No matching runbooks found for this incident.",
            "sources": [],
            "suggested_actions": ["Manually investigate the incident and consider creating a new runbook."],
        }


# ------------------------------------------------------------------
# Module-level async convenience functions used by API routes
# ------------------------------------------------------------------

import asyncio as _asyncio
import uuid as _uuid


async def query(question: str, top_k: int = 3) -> dict:
    """Async wrapper so routes can ``from app.rag.engine import query``."""
    engine = RAGEngine.get_instance()
    return await _asyncio.to_thread(engine.query, question, top_k=top_k)


async def diagnose_incident(incident: dict) -> dict:
    """Accept a full incident dict and run RAG diagnosis asynchronously."""
    engine = RAGEngine.get_instance()
    return await _asyncio.to_thread(
        engine.diagnose_incident,
        title=incident.get("title", ""),
        description=incident.get("description", ""),
        logs=incident.get("logs", ""),
    )


async def ingest_document(
    title: str,
    content: str,
    category: str = "general",
    doc_id: str | None = None,
) -> dict:
    """Chunk and index a document. Returns ``{"chunks": int, "document_id": str}``."""
    engine = RAGEngine.get_instance()
    resolved_id = doc_id or _uuid.uuid4().hex[:12]
    n = await _asyncio.to_thread(
        engine.ingest_runbook,
        title,
        content,
        runbook_id=resolved_id,
        category=category,
    )
    return {"chunks": n, "document_id": resolved_id}


async def delete_document(doc_id: str) -> None:
    """Delete all indexed chunks belonging to *doc_id*."""
    engine = RAGEngine.get_instance()
    await _asyncio.to_thread(engine.retriever.delete_document, doc_id)
