# 🛡️ SentinelAI — Master Execution Plan

> **AI Incident Command Center — Self-Healing DevOps Platform**
> An enterprise-grade RAG-powered system that detects anomalies in production logs, diagnoses root causes using RAG over runbooks & past incidents, and auto-remediates or alerts engineers with full context.

> [!IMPORTANT]
> **Continuity Directive:** This plan is the single source of truth. If the AI model, account, or session changes, read this file first and resume from the current phase marked `🔄 IN PROGRESS`. Update status after completing each phase.

---

## 📍 Project Location

```
c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\
```

## 🧰 Environment

| Tool     | Version     |
|----------|-------------|
| Node.js  | v26.13.0    |
| Python   | 3.14.5      |
| npm      | 11.20.0     |
| Git      | 2.55.0      |

---

## 🎨 Design System — "Mission Violet"

A dark command-center aesthetic: **deep charcoal base + vibrant violet primary + mint/emerald success + amber warnings + coral errors**. No basic blue-white-gray.

### Color Palette

| Token                | Hex       | Usage                              |
|----------------------|-----------|------------------------------------|
| `--bg-base`          | `#0B0B11` | Page background                    |
| `--bg-surface`       | `#13131D` | Card/panel background              |
| `--bg-elevated`      | `#1C1C2E` | Elevated cards, modals, dropdowns  |
| `--bg-hover`         | `#252540` | Hover states                       |
| `--border-default`   | `#2A2A42` | Card borders, dividers             |
| `--border-active`    | `#8B5CF6` | Active/focus borders               |
| `--primary`          | `#8B5CF6` | Buttons, links, highlights (Violet)|
| `--primary-hover`    | `#A78BFA` | Hover on primary elements          |
| `--primary-muted`    | `#8B5CF620`| Badges, subtle backgrounds        |
| `--accent-cyan`      | `#22D3EE` | Metrics, data points, charts       |
| `--accent-mint`      | `#06D6A0` | Success, healthy, resolved         |
| `--accent-amber`     | `#FFB627` | Warning, degraded                  |
| `--accent-coral`     | `#EF4444` | Critical, errors, downtime         |
| `--text-primary`     | `#F1F0F5` | Headings, body text                |
| `--text-secondary`   | `#9CA3AF` | Labels, descriptions               |
| `--text-muted`       | `#6B7280` | Timestamps, metadata               |

### Typography

| Element     | Font                    | Size   | Weight |
|-------------|-------------------------|--------|--------|
| H1          | Inter                   | 28px   | 700    |
| H2          | Inter                   | 22px   | 600    |
| H3          | Inter                   | 18px   | 600    |
| Body        | Inter                   | 14px   | 400    |
| Code/Logs   | JetBrains Mono          | 13px   | 400    |
| Badge/Label | Inter                   | 12px   | 500    |

### Component Design Principles

- **Cards:** `bg-surface` with `border-default` border, 12px radius, subtle `box-shadow: 0 1px 3px rgba(0,0,0,0.3)`
- **Buttons Primary:** `bg-primary` → `bg-primary-hover` on hover, smooth 150ms transitions
- **Status Indicators:** Pulsing dot (green/amber/red) with glow effect
- **Charts:** Gradient fills with `accent-cyan` to `primary` spectrum
- **Sidebar:** `bg-base` with `border-default` right border, collapsible

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    FRONTEND (Next.js)                     │
│  Dashboard │ Incidents │ Runbooks │ Analytics │ Settings  │
│        WebSocket ↕ REST API ↕ Server Actions              │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────────────┐
│                   BACKEND (FastAPI)                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────────┐  │
│  │ Incidents│ │ RAG      │ │ Anomaly  │ │ WebSocket  │  │
│  │ Service  │ │ Engine   │ │ Detector │ │ Manager    │  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────────────┘  │
│       │             │            │                        │
│  ┌────┴─────┐ ┌─────┴────┐ ┌────┴─────┐                 │
│  │PostgreSQL│ │ChromaDB  │ │ML Models │                  │
│  │(Data)    │ │(Vectors) │ │(Sklearn) │                  │
│  └──────────┘ └──────────┘ └──────────┘                  │
│                     │                                     │
│              ┌──────┴──────┐                              │
│              │ Gemini API  │                              │
│              │ (LLM/RAG)  │                              │
│              └─────────────┘                              │
└──────────────────────────────────────────────────────────┘
```

---

## 📂 File Structure

```
sentinel-ai/
├── frontend/                        # Next.js 15 App
│   ├── src/
│   │   ├── app/                     # App Router pages
│   │   │   ├── layout.tsx           # Root layout
│   │   │   ├── page.tsx             # Dashboard (home)
│   │   │   ├── incidents/
│   │   │   │   ├── page.tsx         # Incidents list
│   │   │   │   └── [id]/page.tsx    # Incident detail
│   │   │   ├── runbooks/
│   │   │   │   └── page.tsx         # Runbook management
│   │   │   ├── analytics/
│   │   │   │   └── page.tsx         # Analytics & metrics
│   │   │   └── settings/
│   │   │       └── page.tsx         # Settings
│   │   ├── components/
│   │   │   ├── ui/                  # Base UI components (shadcn)
│   │   │   ├── layout/
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   ├── Header.tsx
│   │   │   │   └── AppShell.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── StatusOverview.tsx
│   │   │   │   ├── IncidentFeed.tsx
│   │   │   │   ├── MetricsChart.tsx
│   │   │   │   └── SystemHealth.tsx
│   │   │   ├── incidents/
│   │   │   │   ├── IncidentCard.tsx
│   │   │   │   ├── IncidentTimeline.tsx
│   │   │   │   ├── RootCausePanel.tsx
│   │   │   │   └── RemediationActions.tsx
│   │   │   └── rag/
│   │   │       ├── ChatInterface.tsx
│   │   │       ├── SourceCitations.tsx
│   │   │       └── RunbookSearch.tsx
│   │   ├── lib/
│   │   │   ├── api.ts               # API client
│   │   │   ├── ws.ts                # WebSocket client
│   │   │   ├── utils.ts             # Helpers
│   │   │   └── constants.ts         # App constants
│   │   ├── hooks/
│   │   │   ├── useWebSocket.ts
│   │   │   ├── useIncidents.ts
│   │   │   └── useMetrics.ts
│   │   ├── types/
│   │   │   └── index.ts             # TypeScript interfaces
│   │   └── styles/
│   │       └── globals.css           # Tailwind + custom props
│   ├── public/
│   ├── tailwind.config.ts
│   ├── next.config.ts
│   ├── tsconfig.json
│   └── package.json
│
├── backend/                          # FastAPI App
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI entry point
│   │   ├── config.py                 # Settings & env vars
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes_incidents.py   # /api/incidents
│   │   │   ├── routes_rag.py         # /api/rag
│   │   │   ├── routes_runbooks.py    # /api/runbooks
│   │   │   ├── routes_metrics.py     # /api/metrics
│   │   │   └── routes_ws.py          # WebSocket endpoint
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── incident.py           # Incident schemas
│   │   │   ├── runbook.py            # Runbook schemas
│   │   │   └── metric.py             # Metric schemas
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── incident_service.py   # Incident CRUD + logic
│   │   │   ├── anomaly_service.py    # Anomaly detection
│   │   │   └── remediation_service.py# Auto-fix execution
│   │   ├── rag/
│   │   │   ├── __init__.py
│   │   │   ├── engine.py             # RAG orchestration
│   │   │   ├── embeddings.py         # Embedding generation
│   │   │   ├── retriever.py          # ChromaDB retrieval
│   │   │   ├── reranker.py           # Result reranking
│   │   │   └── chunker.py            # Document chunking
│   │   ├── ml/
│   │   │   ├── __init__.py
│   │   │   ├── anomaly_detector.py   # Isolation Forest model
│   │   │   ├── log_parser.py         # Log parsing & features
│   │   │   └── trainer.py            # Model training script
│   │   └── db/
│   │       ├── __init__.py
│   │       ├── database.py           # SQLite connection
│   │       └── seed.py               # Seed data
│   ├── data/
│   │   ├── runbooks/                 # Sample runbooks (.md)
│   │   ├── sample_logs/              # Sample log files
│   │   └── models/                   # Trained ML models
│   ├── tests/
│   │   ├── test_incidents.py
│   │   ├── test_rag.py
│   │   ├── test_anomaly.py
│   │   └── conftest.py
│   ├── requirements.txt
│   └── pyproject.toml
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   └── SETUP.md
│
├── .gitignore
├── README.md
└── docker-compose.yml (optional)
```

---

## 📋 Execution Phases

### Phase 1: Project Scaffolding

**Status: ✅ DONE**

- [x] Create directory structure
- [x] Initialize Git
- [x] Initialize Next.js frontend with TypeScript + Tailwind
- [x] Initialize Python backend with FastAPI
- [x] Set up design tokens (CSS custom properties in `globals.css`)
- [x] Create `.gitignore`, `README.md`

**Verification:** `npm run build` / `npm run dev` builds & starts frontend; `uvicorn app.main:app` starts backend.

---

### Phase 2: Backend Core

**Status: ✅ DONE**

- [x] Create FastAPI app with CORS, latency middleware, global error handling, `/healthz`, `/readyz`
- [x] Define Pydantic models (Incident, Runbook, Metric)
- [x] Set up SQLite with aiosqlite (WAL mode + 30s busy timeout)
- [x] Create CRUD routes: incidents, runbooks, metrics, anomaly
- [x] Add WebSocket endpoint (`/ws/events`) for real-time events
- [x] Seed database with realistic demo data + 24h timeseries metrics + runbooks
- [x] Write pytest suite (`tests/test_incidents.py`, `tests/test_endpoints_e2e.py`)

**Verification:** All API endpoints and probes pass HTTP + WebSocket tests.

---

### Phase 3: RAG Engine

**Status: ✅ DONE**

- [x] Set up ChromaDB (with automatic persistent in-memory vector fallback)
- [x] Create document chunker (recursive text splitter)
- [x] Create embedding pipeline (Gemini embeddings + TF-IDF offline fallback)
- [x] Build retriever with similarity search & document lifecycle sync
- [x] Add reranker for improved relevance (Jaccard + rank + title boost)
- [x] Create RAG orchestration (`retrieve → rerank → prompt → generate`)
- [x] Integrate Gemini API for answer generation (with offline excerpt fallback)
- [x] Create runbook ingestion & deletion sync in `routes_runbooks.py`
- [x] Write 5 realistic DevOps runbooks (`backend/data/runbooks/*.md`)
- [x] Write tests for RAG pipeline (`tests/test_rag.py`, `tests/test_endpoints_e2e.py`)

**Verification:** Upload/seed runbooks → query `/api/rag/query` → get cited, relevant answers.

---

### Phase 4: ML Anomaly Detection

**Status: ✅ DONE**

- [x] Create log parser (extract features: error rate, latency, request/error counts, warning rate)
- [x] Generate synthetic training data (normal + anomalous patterns)
- [x] Train Isolation Forest model (`anomaly_model.joblib` & `anomaly_scaler.joblib`)
- [x] Create anomaly scoring API endpoints (`/api/anomaly/analyze`, `/api/anomaly/score-logs`, `/api/anomaly/simulate`)
- [x] Create sample logs (`data/sample_logs/normal.log`, `anomalous.log`) & simulator endpoint
- [x] Connect anomaly alerts to incident creation & WebSocket broadcast
- [x] Write tests for ML pipeline (`tests/test_anomaly.py`, `tests/test_endpoints_e2e.py`)

**Verification:** Inject anomalous logs via `/api/anomaly/simulate` or `/api/anomaly/score-logs` → ML detects & creates incident live.

---

### Phase 5: Frontend Foundation

**Status: ✅ DONE**

- [x] Configure Tailwind v4 with custom Mission Violet design tokens
- [x] Create `ClientLayout` AppShell (Sidebar + Header + Content area + mobile drawer)
- [x] Create collapsible Sidebar with navigation (`/`, `/incidents`, `/runbooks`, `/analytics`, `/chat`, `/settings`)
- [x] Create Header with `⌘K` quick search, live notification bell dropdown, sound mute toggle, WebSocket badge
- [x] Set up typed API client (`src/lib/api.ts`)
- [x] Set up singleton `WebSocketProvider` + `useWebSocket` hook
- [x] Create loading skeletons and React error boundaries (`error.tsx`, `global-error.tsx`, `not-found.tsx`)

**Verification:** App shell renders cleanly and navigates across all routes.

---

### Phase 6: Frontend Pages

**Status: ✅ DONE**

- [x] **Dashboard (`/`):** Status overview cards, Live Anomaly Simulator, live incident feed, 24h metrics chart from `/api/metrics/timeseries`, system health grid
- [x] **Incidents List (`/incidents`):** Filterable table + working "New Incident" modal
- [x] **Incident Detail (`/incidents/[id]`):** Timeline view, workflow status transitions, optional log attachment, RAG root cause analysis, follow-up AI Q&A, remediation actions
- [x] **Runbooks (`/runbooks`):** Upload/create, list, delete (synced with vector store), search & preview
- [x] **Analytics (`/analytics`):** Charts (severity & status pie charts, service breakdown bar chart, MTTR, resolution rate)
- [x] **RAG Chat (`/chat`):** Full chat interface with starter prompt chips and expandable source citations

**Verification:** `npm run build` compiles all 9 routes with 0 errors; live SSR/HTTP verification passed (`200 OK`).

---

### Phase 7: Real-time & Integration

**Status: ✅ DONE**

- [x] WebSocket: Live incident & telemetry auto-refresh across Dashboard, Incidents, and Incident Detail
- [x] WebSocket: Live notification bell stream and toast stack (`incident_created`, `incident_updated`, `diagnosis_complete`, `remediation_executed`, `anomaly_detected`)
- [x] Connect anomaly simulator → Isolation Forest → incident creation → live dashboard update
- [x] Connect incident → RAG diagnosis → suggested remediation → status transition flow
- [x] Add sound/visual critical alert indicator (Web Audio chime + mute toggle + pulsing coral toast)

**Verification:** Live HTTP + WebSocket E2E test verified full flow over `ws://127.0.0.1:8000/ws/events`.

---

### Phase 8: Testing & Polish

**Status: ✅ DONE**

- [x] Backend: pytest suite (`tests/test_incidents.py`, `tests/test_rag.py`, `tests/test_anomaly.py`, `tests/test_endpoints_e2e.py`) — 30/30 passed
- [x] Live E2E: HTTP + WebSocket flow verified against running uvicorn + Next.js production server
- [x] Responsive: Mobile navigation drawer + collapsible desktop sidebar
- [x] Documentation: `manual/MASTER-PLAN.md`, `manual/RELIABILITY-AND-SECURITY.md`, `C:\User Manual Setup\SentinelAI\USER-MANUAL.md`
- [x] Demo script: Included in `USER-MANUAL.md` for placement interviews

**Verification:** 30/30 pytest tests pass; Next.js `npm run build` passes; live E2E HTTP+WS check passes.

---

## 🔑 API Keys Required

| Service    | Environment Variable        | How to Get                                      |
|------------|-----------------------------|-------------------------------------------------|
| Gemini API | `GEMINI_API_KEY`            | [Google AI Studio](https://aistudio.google.com) |

> [!NOTE]
> The project uses **SQLite** (file-based) and **ChromaDB** (local) so no external database setup is needed. The only external dependency is the Gemini API key for LLM responses.

---

## 🚀 Quick Start (For Any Session)

```bash
# Backend
cd "c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\backend"
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
python -m app.main

# Frontend (new terminal)
cd "c:\Users\Tarun kumar\OneDrive\Desktop\VS Code__Desktop\RAG project\sentinel-ai\frontend"
npm install && npm run dev
```

---

## 📊 Current Progress Tracker

| Phase | Description             | Status         | Last Updated |
|-------|-------------------------|----------------|--------------|
| 1     | Project Scaffolding     | ✅ DONE         | 2026-11-26   |
| 2     | Backend Core            | ✅ DONE         | 2026-11-26   |
| 3     | RAG Engine              | ✅ DONE         | 2026-11-26   |
| 4     | ML Anomaly Detection    | ✅ DONE         | 2026-11-26   |
| 5     | Frontend Foundation     | ✅ DONE         | 2026-11-26   |
| 6     | Frontend Pages          | ✅ DONE         | 2026-11-26   |
| 7     | Real-time Integration   | ✅ DONE         | 2026-11-26   |
| 8     | Testing & Polish        | ✅ DONE         | 2026-11-26   |
