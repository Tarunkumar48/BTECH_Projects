# 🛡️ SentinelAI — User Manual

**AI Incident Command Center — Self-Healing DevOps Platform**

> This manual is fully self-contained. Follow it to set up, run, and maintain SentinelAI from scratch on any Windows machine.

---

## Project Location

```
c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\
├── frontend\       ← Next.js 16 (TypeScript + Tailwind)
├── backend\        ← FastAPI (Python 3.14)
│   ├── app\        ← Main application code
│   ├── data\       ← Runbooks + ML models
│   └── tests\      ← pytest test suite
└── README.md
```

---

## Prerequisites

| Tool     | Minimum Version | Install From                        |
|----------|-----------------|-------------------------------------|
| Node.js  | 18+             | https://nodejs.org                  |
| Python   | 3.11+           | https://python.org                  |
| Git      | 2.40+           | https://git-scm.com                 |
| npm      | 9+              | Bundled with Node.js                |

---

## First-Time Setup

### 1. Backend

```bat
cd "c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\backend"

REM Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

REM Install all dependencies
pip install -r requirements.txt

REM Configure environment (edit your Gemini API key)
copy .env .env.local
notepad .env
```

Add your `GEMINI_API_KEY` in `.env` (get it free at https://aistudio.google.com).

```bat
REM Train the anomaly detection ML model
python -m app.ml.trainer

REM Start the backend server
python -m app.main
```

Backend runs at: **http://localhost:8000**  
API docs at: **http://localhost:8000/docs**

---

### 2. Frontend

Open a **second terminal**:

```bat
cd "c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\frontend"
npm install
npm run dev
```

Frontend runs at: **http://localhost:3000**

---

## Daily Start (after first setup)

```bat
REM Terminal 1 — Backend
cd "c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\backend"
venv\Scripts\activate
python -m app.main

REM Terminal 2 — Frontend
cd "c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\frontend"
npm run dev
```

---

## Running Tests

```bat
cd "c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\backend"
venv\Scripts\activate
pytest tests\ -v
```

---

## Environment Variables

File: `backend\.env`

| Variable           | Default         | Description                        |
|--------------------|-----------------|------------------------------------|
| `GEMINI_API_KEY`   | _(empty)_       | Google AI Studio key for LLM + RAG |
| `DATABASE_URL`     | `sentinel.db`   | SQLite file path                   |
| `CHROMA_PERSIST_DIR` | `./chroma_data` | ChromaDB vector store path       |
| `DEBUG`            | `True`          | FastAPI debug mode                 |

> **Without a Gemini API key:** The RAG engine still works via TF-IDF fallback — it retrieves and shows relevant runbook chunks, just without the LLM-generated answer.

---

## Architecture Summary

```
Browser (Next.js:3000)
    ↕ REST API + WebSocket
FastAPI (Python:8000)
    ├── Incidents CRUD (SQLite)
    ├── RAG Engine (ChromaDB + Gemini)
    ├── Anomaly Detector (Isolation Forest)
    └── WebSocket (real-time events)
```

---

## Key Files

| File | Purpose |
|------|---------|
| `backend/app/main.py` | FastAPI app entry point |
| `backend/app/rag/engine.py` | RAG orchestration |
| `backend/app/ml/anomaly_detector.py` | ML model |
| `backend/app/ml/trainer.py` | Train the model |
| `backend/data/runbooks/*.md` | Knowledge base |
| `frontend/src/app/page.tsx` | Dashboard |
| `frontend/src/app/incidents/` | Incidents pages |
| `frontend/src/lib/api.ts` | API client |
| `frontend/src/lib/constants.ts` | Design tokens + config |

---

## Placement Interview Demo Script

1. Open http://localhost:3000 — show the **live dashboard** (violet theme, real-time metrics)
2. Click an incident → show **AI Diagnose** button
3. Click Diagnose → RAG retrieves runbooks, Gemini generates root cause + actions
4. Click a remediation action → incident updates to "mitigating" in real-time
5. Go to **Runbooks** — show the indexed knowledge base
6. Go to **Analytics** — show the charts (by severity, by service, MTTR)
7. Explain the ML layer: "Isolation Forest trained on 1000 synthetic normal samples detects anomalies in real-time metrics"

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError` | `venv\Scripts\activate` then re-run |
| `CORS error` in browser | Make sure backend is running on port 8000 |
| RAG returns no sources | Add runbooks via the UI or seed DB |
| WebSocket shows "Disconnected" | Check backend is running; it auto-reconnects |
| ChromaDB error on startup | Delete `backend\chroma_data\` folder and restart |
