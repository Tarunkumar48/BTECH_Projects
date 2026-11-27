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

### Phase 1: Project Scaffolding ✅ DONE / 🔄 IN PROGRESS / ⬜ PENDING

**Status: 🔄 IN PROGRESS**

- [ ] Create directory structure
- [ ] Initialize Git
- [ ] Initialize Next.js frontend with TypeScript + Tailwind
- [ ] Install shadcn/ui components
- [ ] Initialize Python backend with FastAPI
- [ ] Set up design tokens (CSS custom properties)
- [ ] Create `.gitignore`, `README.md`

**Verification:** `npm run dev` starts frontend; `python -m app.main` starts backend.

---

### Phase 2: Backend Core

**Status: ⬜ PENDING**

- [ ] Create FastAPI app with CORS, error handling
- [ ] Define Pydantic models (Incident, Runbook, Metric)
- [ ] Set up SQLite with aiosqlite
- [ ] Create CRUD routes: incidents, runbooks, metrics
- [ ] Add WebSocket endpoint for real-time events
- [ ] Seed database with realistic demo data
- [ ] Write tests for all routes

**Verification:** All API endpoints return correct data via curl/httpie. Tests pass.

---

### Phase 3: RAG Engine

**Status: ⬜ PENDING**

- [ ] Set up ChromaDB (local persistent)
- [ ] Create document chunker (recursive text splitter)
- [ ] Create embedding pipeline (Gemini embeddings or sentence-transformers)
- [ ] Build retriever with similarity search + metadata filtering
- [ ] Add reranker for improved relevance
- [ ] Create RAG orchestration (retrieve → rerank → prompt → generate)
- [ ] Integrate Gemini API for answer generation
- [ ] Create runbook ingestion endpoint
- [ ] Write sample runbooks (5-6 realistic DevOps runbooks)
- [ ] Write tests for RAG pipeline

**Verification:** Upload a runbook → ask a question → get a cited, relevant answer.

---

### Phase 4: ML Anomaly Detection

**Status: ⬜ PENDING**

- [ ] Create log parser (extract features: error rate, latency, status codes)
- [ ] Generate synthetic training data (normal + anomalous patterns)
- [ ] Train Isolation Forest model
- [ ] Create anomaly scoring API endpoint
- [ ] Create log ingestion simulator (fake live logs)
- [ ] Connect anomaly alerts to incident creation
- [ ] Write tests for ML pipeline

**Verification:** Inject anomalous logs → system detects + creates incident automatically.

---

### Phase 5: Frontend Foundation

**Status: ⬜ PENDING**

- [ ] Configure Tailwind with custom design tokens
- [ ] Create AppShell (Sidebar + Header + Content area)
- [ ] Create Sidebar with navigation (icons, active state, collapse)
- [ ] Create Header with search, notifications, user avatar
- [ ] Set up API client (fetch wrapper with error handling)
- [ ] Set up WebSocket hook
- [ ] Create loading states, error boundaries

**Verification:** App shell renders with navigation between all pages.

---

### Phase 6: Frontend Pages

**Status: ⬜ PENDING**

- [ ] **Dashboard:** Status overview cards, incident feed, metrics charts, system health grid
- [ ] **Incidents List:** Filterable table with severity badges, timestamps, status
- [ ] **Incident Detail:** Timeline view, root cause panel, RAG chat, remediation actions
- [ ] **Runbooks:** Upload, list, search runbooks with preview
- [ ] **Analytics:** Charts (incident trends, MTTR, severity distribution)
- [ ] **RAG Chat:** Full chat interface with source citations

**Verification:** All pages render with real data from backend. Interactive elements work.

---

### Phase 7: Real-time & Integration

**Status: ⬜ PENDING**

- [ ] WebSocket: Live incident updates on dashboard
- [ ] WebSocket: Real-time log streaming in incident detail
- [ ] Connect anomaly detector → incident creation → dashboard update flow
- [ ] Connect incident → RAG diagnosis → suggested remediation flow
- [ ] Add toast notifications for new incidents
- [ ] Add sound/visual alert for critical incidents

**Verification:** Full flow works: anomaly detected → incident created → RAG diagnoses → shows on dashboard in real-time.

---

### Phase 8: Testing & Polish

**Status: ⬜ PENDING**

- [ ] Backend: pytest for all endpoints + services + RAG
- [ ] Frontend: Component tests (key components)
- [ ] E2E: Full flow test (anomaly → diagnosis → resolution)
- [ ] Performance: Lighthouse audit (aim >90)
- [ ] Accessibility: Keyboard navigation, ARIA labels
- [ ] Responsive: Mobile-friendly sidebar collapse
- [ ] Documentation: README, API docs, architecture diagram
- [ ] Demo script: Written demo walkthrough for placement interview

**Verification:** All tests pass. Demo flow is smooth. Docs are complete.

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
