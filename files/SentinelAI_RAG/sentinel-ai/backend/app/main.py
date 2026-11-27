"""SentinelAI — FastAPI application entry-point."""
from __future__ import annotations

import contextlib
import logging
import time

import aiosqlite
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

# Configure production-ready structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
)
# Prevent httpx from logging full external request metadata at INFO level
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger("sentinel.core")

from app.config import settings
from app.db.database import init_db
from app.db.seed import seed_if_empty

from app.api.routes_incidents import router as incidents_router
from app.api.routes_runbooks import router as runbooks_router
from app.api.routes_metrics import router as metrics_router
from app.api.routes_rag import router as rag_router
from app.api.routes_ws import router as ws_router
from app.api.routes_anomaly import router as anomaly_router


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise the database and seed sample data on startup."""
    await init_db()
    async with aiosqlite.connect(settings.DATABASE_URL) as db:
        db.row_factory = aiosqlite.Row
        await seed_if_empty(db)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="AI Incident Command Center — Self-Healing DevOps Platform",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(incidents_router)
app.include_router(runbooks_router)
app.include_router(metrics_router)
app.include_router(rag_router)
app.include_router(ws_router)
app.include_router(anomaly_router)


# ---------------------------------------------------------------------------
# Security & Crash Resilience: Global Exception Handling & Health Probes
# ---------------------------------------------------------------------------

@app.middleware("http")
async def security_and_latency_middleware(request: Request, call_next):
    """Logs requests, captures latencies, and shields against uncaught pipeline crashes."""
    start_time = time.perf_counter()
    try:
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start_time) * 1000
        # Add latency header for observability
        response.headers["X-Response-Time-Ms"] = f"{duration_ms:.2f}"
        return response
    except Exception as exc:
        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.error(
            "Unhandled server error on %s %s after %.2fms: %s",
            request.method,
            request.url.path,
            duration_ms,
            exc,
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "InternalServerError",
                "message": "A protected system error occurred. The incident has been recorded safely.",
                "path": request.url.path,
            },
        )


@app.get("/healthz", tags=["health"])
async def healthz():
    """Kubernetes / SRE Liveness Probe."""
    return {"status": "healthy", "service": settings.APP_NAME}


@app.get("/readyz", tags=["health"])
async def readyz():
    """Kubernetes / SRE Readiness Probe — verifies SQLite connection availability."""
    try:
        async with aiosqlite.connect(settings.DATABASE_URL, timeout=5.0) as db:
            await db.execute("SELECT 1;")
        return {"status": "ready", "database": "connected"}
    except Exception as e:
        logger.error("Readiness check failed: %s", e)
        return JSONResponse(status_code=503, content={"status": "not_ready", "reason": str(e)})


@app.get("/", tags=["health"])
async def root():
    """Health-check / info endpoint."""
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "running",
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
