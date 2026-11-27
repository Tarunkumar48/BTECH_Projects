"""SentinelAI — Vector-store retriever with ChromaDB and semantic in-memory fallback."""
from __future__ import annotations

import json
import math
import re
import uuid
from pathlib import Path
from typing import Any

try:
    import chromadb
    from chromadb.config import Settings
    _CHROMADB_AVAILABLE = True
except Exception:
    _CHROMADB_AVAILABLE = False


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two dense float vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class _InMemoryRetriever:
    """Persistent JSON vector store used when ChromaDB is unavailable (e.g. Python 3.14 DLL limits).

    Supports dense semantic embeddings when an ``EmbeddingService`` is supplied,
    falling back seamlessly to token Jaccard overlap when embeddings are missing or offline.
    """

    def __init__(
        self,
        persist_dir: str = "./chroma_data",
        embedding_service: Any | None = None,
    ) -> None:
        self.persist_path = Path(persist_dir) / "in_memory_store.json"
        self._embedder = embedding_service
        self._docs: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if self.persist_path.exists():
            try:
                with open(self.persist_path, "r", encoding="utf-8") as f:
                    self._docs = json.load(f)
            except Exception:
                self._docs = {}

    def _save(self) -> None:
        try:
            self.persist_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.persist_path, "w", encoding="utf-8") as f:
                json.dump(self._docs, f)
        except Exception:
            pass

    def add_documents(self, documents: list[dict]) -> None:
        if not documents:
            return
        texts = [d["text"] for d in documents]
        vectors: list[list[float]] | None = None
        if self._embedder is not None:
            try:
                vectors = self._embedder.embed_batch(texts)
            except Exception:
                vectors = None

        for idx, doc in enumerate(documents):
            doc_id = doc.get("id", str(uuid.uuid4()))
            entry: dict[str, Any] = {
                "text": doc["text"],
                "metadata": doc.get("metadata", {}),
            }
            if vectors and idx < len(vectors):
                entry["embedding"] = vectors[idx]
            self._docs[doc_id] = entry
        self._save()

    def delete_document(self, doc_id: str) -> None:
        to_del = [k for k in self._docs if k.startswith(doc_id)]
        for k in to_del:
            self._docs.pop(k, None)
        self._save()

    def search(self, query_text: str, top_k: int = 5) -> list[dict]:
        if not self._docs:
            return []

        query_vec: list[float] | None = None
        if self._embedder is not None:
            try:
                query_vec = self._embedder.embed_text(query_text)
            except Exception:
                query_vec = None

        def tokenize(text: str) -> set[str]:
            return set(re.findall(r"\w+", text.lower()))

        q_tokens = tokenize(query_text)
        scored: list[dict] = []

        for doc in self._docs.values():
            doc_vec = doc.get("embedding")
            if query_vec and doc_vec and len(query_vec) == len(doc_vec):
                sim = _cosine_similarity(query_vec, doc_vec)
            else:
                d_tokens = tokenize(doc["text"])
                union = q_tokens | d_tokens
                sim = (len(q_tokens & d_tokens) / len(union)) if union else 0.0

            title = (doc.get("metadata") or {}).get("title", "").lower()
            if q_tokens and any(t in title for t in q_tokens):
                sim += 0.1

            scored.append({
                "text": doc["text"],
                "metadata": doc.get("metadata", {}),
                "score": round(max(0.0, 1.0 - sim), 4),
            })

        scored.sort(key=lambda x: x["score"])
        return scored[:top_k]

    def count(self) -> int:
        return len(self._docs)


class ChromaRetriever:
    """Vector store retriever backed by ChromaDB (with automatic semantic JSON fallback)."""

    def __init__(
        self,
        persist_dir: str = "./chroma_data",
        collection_name: str = "runbooks",
        embedding_service: Any | None = None,
    ) -> None:
        self._embedder = embedding_service
        self._use_chroma = _CHROMADB_AVAILABLE
        if self._use_chroma:
            try:
                self._client = chromadb.PersistentClient(
                    path=persist_dir,
                    settings=Settings(anonymized_telemetry=False),
                )
                self._collection = self._client.get_or_create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": "cosine"},
                )
            except Exception:
                self._use_chroma = False

        if not self._use_chroma:
            self._fallback = _InMemoryRetriever(
                persist_dir=persist_dir,
                embedding_service=embedding_service,
            )

    def add_documents(self, documents: list[dict]) -> None:
        if not documents:
            return
        if not self._use_chroma:
            self._fallback.add_documents(documents)
            return

        ids: list[str] = []
        texts: list[str] = []
        metadatas: list[dict[str, Any]] = []

        for doc in documents:
            doc_id = doc.get("id", str(uuid.uuid4()))
            ids.append(doc_id)
            texts.append(doc["text"])
            clean_meta: dict[str, Any] = {}
            for k, v in (doc.get("metadata") or {}).items():
                if isinstance(v, (str, int, float, bool)):
                    clean_meta[k] = v
                else:
                    clean_meta[k] = str(v)
            metadatas.append(clean_meta)

        if self._embedder is not None:
            embeddings = self._embedder.embed_batch(texts)
            self._collection.add(
                ids=ids,
                documents=texts,
                metadatas=metadatas,
                embeddings=embeddings,
            )
        else:
            self._collection.add(ids=ids, documents=texts, metadatas=metadatas)

    def delete_document(self, doc_id: str) -> None:
        if not self._use_chroma:
            self._fallback.delete_document(doc_id)
            return
        all_ids = self._collection.get()["ids"]
        to_delete = [i for i in all_ids if i.startswith(doc_id)]
        if to_delete:
            self._collection.delete(ids=to_delete)

    def search(self, query_text: str, top_k: int = 5) -> list[dict]:
        if not self._use_chroma:
            return self._fallback.search(query_text, top_k)
        if self._collection.count() == 0:
            return []

        if self._embedder is not None:
            q_vec = self._embedder.embed_text(query_text)
            results = self._collection.query(
                query_embeddings=[q_vec],
                n_results=min(top_k, self._collection.count()),
            )
        else:
            results = self._collection.query(
                query_texts=[query_text],
                n_results=min(top_k, self._collection.count()),
            )

        output: list[dict] = []
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for text, meta, dist in zip(documents, metadatas, distances):
            output.append({"text": text, "metadata": meta or {}, "score": dist})
        return output

    def count(self) -> int:
        if not self._use_chroma:
            return self._fallback.count()
        return self._collection.count()
