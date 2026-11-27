from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/rag", tags=["rag"])


@router.get("/status")
async def rag_status():
    """Report live RAG engine configuration, vector store count, and Gemini LLM mode."""
    from app.rag.engine import RAGEngine

    engine = RAGEngine.get_instance()
    return {
        "gemini_configured": bool(engine._api_key),
        "llm_mode": f"Gemini ({engine._model_name})" if engine._api_key else "Offline Runbook Synthesis",
        "embedding_mode": "Gemini gemini-embedding-001" if engine.embeddings.is_using_gemini else "TF-IDF Fallback",
        "vector_backend": "ChromaDB" if getattr(engine.retriever, "_use_chroma", False) else "In-Memory Persistent JSON",
        "indexed_chunks": engine.retriever.count(),
    }


@router.post("/query")
async def rag_query(body: dict):
    """Query the RAG engine with a natural-language question."""
    question = body.get("question", "")
    if not question:
        return {"error": "A 'question' field is required."}

    try:
        from app.rag.engine import query as rag_query_fn
        result = await rag_query_fn(question)
        return {
            "answer": result.get("answer", ""),
            "sources": result.get("sources", []),
        }
    except Exception as exc:
        return {
            "error": f"RAG engine is not initialised or encountered an error: {exc}",
            "answer": "",
            "sources": [],
        }


@router.post("/ingest")
async def rag_ingest(body: dict):
    """Ingest a document into the RAG knowledge base."""
    title = body.get("title", "")
    content = body.get("content", "")
    category = body.get("category", "general")

    if not title or not content:
        return {"error": "'title' and 'content' fields are required."}

    try:
        from app.rag.engine import ingest_document
        result = await ingest_document(title, content, category)
        return {"status": "ingested", "detail": result}
    except Exception as exc:
        return {
            "error": f"RAG engine is not initialised or encountered an error: {exc}",
            "status": "failed",
        }
