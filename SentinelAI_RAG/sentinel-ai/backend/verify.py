"""Quick standalone verification — no pytest needed, no chromadb import."""
import sys
import numpy as np

passed = 0
failed = 0

def test(name, cond, msg=""):
    global passed, failed
    if cond:
        print(f"  PASS  {name}")
        passed += 1
    else:
        print(f"  FAIL  {name}  {msg}")
        failed += 1

# ── LogParser ─────────────────────────────────────────────────────
print("\n=== LogParser ===")
from app.ml.log_parser import LogParser
p = LogParser()

r = p.parse_log_line("[2024-01-15T14:23:01.123Z] ERROR [api-gateway] Request failed after 1234ms: timeout")
test("valid ERROR line parsed",    r is not None)
test("level == ERROR",             r and r["level"] == "ERROR")
test("service == api-gateway",     r and r["service"] == "api-gateway")

r2 = p.parse_log_line("garbage !!!!")
test("invalid line → None",        r2 is None)

r3 = p.parse_log_line("")
test("empty line → None",          r3 is None)

entries = [
    {"level": "ERROR", "service": "api", "latency_ms": 500},
    {"level": "INFO",  "service": "api", "latency_ms": 100},
    {"level": "ERROR", "service": "api", "latency_ms": 800},
    {"level": "INFO",  "service": "api", "latency_ms": 120},
]
feats = p.extract_features(entries)
test("error_rate == 0.5",          abs(feats["error_rate"] - 0.5) < 0.01)
test("request_count == 4",         feats["request_count"] == 4)
test("avg_latency_ms > 0",         feats["avg_latency_ms"] > 0)

# ── AnomalyDetector ───────────────────────────────────────────────
print("\n=== AnomalyDetector ===")
from app.ml.anomaly_detector import AnomalyDetector

rng = np.random.default_rng(42)
normal = rng.uniform(
    low=[0.001, 50, 200, 100, 0, 0.01],
    high=[0.03, 200, 800, 1000, 5, 0.05],
    size=(500, 6)
)
det = AnomalyDetector()
stats = det.train(normal)
test("training returns stats dict",  isinstance(stats, dict))
test("n_samples == 500",             stats.get("n_samples") == 500)
test("n_features == 6",              stats.get("n_features") == 6)

norm_pt = np.array([[0.01, 120.0, 400.0, 500, 2, 0.02]])
rn = det.predict(norm_pt)
test("predict returns dict",         isinstance(rn, dict))
test("predict has is_anomaly key",   "is_anomaly" in rn)
test("predict has score key",        "score" in rn)

anom_pt = np.array([[0.95, 8000.0, 15000.0, 5, 80, 0.9]])
ra = det.predict(anom_pt)
test("extreme anomaly detected",     ra["is_anomaly"] is True)

# ── Chunker ───────────────────────────────────────────────────────
print("\n=== Chunker ===")
from app.rag.chunker import RecursiveTextChunker
c = RecursiveTextChunker(chunk_size=100, chunk_overlap=10)

short = c.chunk_document("Doc", "Short text.")
test("short text → at least 1 chunk",  len(short) >= 1)
test("chunk has text key",             "text" in short[0])
test("chunk metadata has title",       short[0]["metadata"]["title"] == "Doc")

long_text = " ".join(["word"] * 300)
chunks = c.chunk_document("Long", long_text)
test("long text → multiple chunks",    len(chunks) > 1)

# ── Reranker ──────────────────────────────────────────────────────
print("\n=== Reranker ===")
from app.rag.reranker import SimpleReranker
rr = SimpleReranker()

results = [
    {"text": "disk space cleanup log rotation",    "metadata": {"title": "Disk"}, "score": 0.5},
    {"text": "cpu high utilisation scaling",        "metadata": {"title": "CPU"},  "score": 0.5},
    {"text": "memory heap garbage collection",      "metadata": {"title": "Mem"},  "score": 0.5},
]
ranked = rr.rerank("disk space full cleanup", results, top_k=3)
test("reranker returns list",          isinstance(ranked, list))
test("disk result ranked first",       ranked[0]["metadata"]["title"] == "Disk")
test("top_k respected",                len(ranked) == 3)

empty = rr.rerank("query", [], top_k=5)
test("empty results → empty list",     empty == [])

# ── Embeddings (fallback) ─────────────────────────────────────────
print("\n=== Embeddings (TF-IDF fallback) ===")
from app.rag.embeddings import EmbeddingService
es = EmbeddingService(api_key="")
vec = es.embed_text("high cpu usage on api-gateway")
test("embed_text returns list",        isinstance(vec, list))
test("embed_text non-empty",           len(vec) > 0)
test("all floats",                     all(isinstance(v, float) for v in vec))

vecs = es.embed_batch(["disk full", "latency spike", "oom"])
test("batch returns 3 vectors",        len(vecs) == 3)
test("all same dimension",             len(set(len(v) for v in vecs)) == 1)

# ── Summary ───────────────────────────────────────────────────────
print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed")
if failed:
    sys.exit(1)
else:
    print("ALL TESTS PASSED")
