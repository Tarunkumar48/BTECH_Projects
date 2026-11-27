# 🛡️ SentinelAI

**AI Incident Command Center — Self-Healing DevOps Platform**

An enterprise-grade RAG-powered system that detects anomalies in production logs, diagnoses root causes using retrieval-augmented generation over runbooks and past incidents, and auto-remediates or alerts engineers with full context.

## Features

- **Real-time Anomaly Detection** — ML-based Isolation Forest monitors service metrics and flags deviations automatically
- **RAG-Powered Diagnosis** — Retrieves relevant runbooks and past incidents via ChromaDB, then generates contextual root-cause analysis with Gemini
- **Auto-Remediation** — Suggests and executes predefined remediation actions (restart, scale, rollback)
- **Incident Timeline** — Full audit trail of every detection, diagnosis, and action
- **Live Dashboard** — WebSocket-driven real-time updates with professional dark-theme UI

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15, TypeScript, Tailwind CSS, shadcn/ui |
| Backend | FastAPI, Python 3.14, async/await |
| Database | SQLite (aiosqlite) |
| Vector Store | ChromaDB (local persistent) |
| LLM | Google Gemini API |
| ML | scikit-learn (Isolation Forest) |
| Real-time | WebSocket |

## Quick Start

```bash
# Start BOTH Backend (FastAPI :8000) & Frontend (Next.js :3000) in one command
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.
*(Backend Swagger docs: [http://localhost:8000/docs](http://localhost:8000/docs))*

## Project Structure

```
sentinel-ai/
├── frontend/          # Next.js 15 App (TypeScript + Tailwind)
├── backend/           # FastAPI (Python)
│   ├── app/
│   │   ├── api/       # REST + WebSocket endpoints
│   │   ├── models/    # Pydantic schemas
│   │   ├── services/  # Business logic
│   │   ├── rag/       # RAG engine (chunker, embeddings, retriever)
│   │   ├── ml/        # Anomaly detection (Isolation Forest)
│   │   └── db/        # SQLite database
│   ├── data/          # Runbooks, sample logs, trained models
│   └── tests/         # pytest test suite
└── docs/              # Architecture & API documentation
```

## Environment Variables

Create `backend/.env`:

```env
GEMINI_API_KEY=your_key_here
```

## License

MIT
