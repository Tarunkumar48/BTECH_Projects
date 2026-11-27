# SentinelAI

### AI Incident Command Center — Self-Healing DevOps Platform

SentinelAI is an AI-powered DevOps incident management platform that detects anomalies in production metrics, investigates potential root causes using Retrieval-Augmented Generation (RAG), and supports automated remediation.

It combines machine learning, LLM-powered diagnosis, runbook retrieval, and real-time monitoring to help engineers investigate and respond to production incidents.

---

## Key Features

- **Real-Time Anomaly Detection** — Uses the Isolation Forest algorithm to identify unusual patterns in service metrics.
- **RAG-Powered Diagnosis** — Retrieves relevant runbooks and historical incidents using ChromaDB and generates contextual root-cause analysis with Google Gemini.
- **Incident Management** — Tracks detected incidents, investigation details, and their lifecycle.
- **Auto-Remediation** — Supports predefined remediation actions such as restart, scaling, and rollback.
- **Incident Timeline** — Maintains a record of incident detection, diagnosis, and remediation activities.
- **Live Dashboard** — Provides real-time updates through WebSocket communication.
- **Runbook Management** — Supports the management and retrieval of operational knowledge.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15, TypeScript |
| UI Framework | Tailwind CSS, shadcn/ui |
| Backend | FastAPI, Python |
| Database | SQLite, aiosqlite |
| Vector Database | ChromaDB |
| LLM | Google Gemini API |
| Machine Learning | scikit-learn, Isolation Forest |
| Real-Time Communication | WebSocket |

---

## System Architecture

The following architecture diagram represents the major components and their interactions within SentinelAI.

```mermaid
flowchart TD
    U["DevOps Operator"]

    subgraph FRONTEND["Frontend - Next.js 15"]
        UI["Dashboard"]
        ANALYTICS["Metrics Analytics"]
        INCIDENT_UI["Incident Views"]
        CHAT["RAG Chat"]
        RUNBOOK_UI["Runbook Views"]
        WS_CLIENT["WebSocket Client"]
        API_CLIENT["API Client"]
    end

    subgraph BACKEND["Backend - FastAPI"]
        MAIN["Application Entry Point"]
        METRICS_API["Metrics API"]
        INCIDENT_API["Incident API"]
        ANOMALY_API["Anomaly API"]
        RAG_API["RAG API"]
        RUNBOOK_API["Runbook API"]
        WS_API["WebSocket API"]
    end

    subgraph DETECTION["Detection and Incident Management"]
        ANOMALY["Anomaly Detection"]
        DETECTOR["Isolation Forest"]
        LOG_PARSER["Log Parser"]
        TRAINER["Model Training"]
        INCIDENT_SERVICE["Incident Service"]
        REMEDIATION["Remediation Service"]
    end

    subgraph RAG["RAG and Knowledge Retrieval"]
        ENGINE["RAG Engine"]
        CHUNKER["Document Chunking"]
        EMBEDDINGS["Embedding Service"]
        RETRIEVER["Knowledge Retriever"]
        RERANKER["Result Reranking"]
        GEMINI["Google Gemini API"]
        CHROMA["ChromaDB"]
    end

    subgraph STORAGE["Data and Persistence"]
        SQLITE[("SQLite Database")]
        MODELS["Data Models"]
        SEED["Initial Data Seed"]
        CONFIG["Application Configuration"]
    end

    U --> UI
    U --> ANALYTICS
    U --> INCIDENT_UI
    U --> CHAT
    U --> RUNBOOK_UI

    UI --> API_CLIENT
    ANALYTICS --> API_CLIENT
    INCIDENT_UI --> API_CLIENT
    CHAT --> API_CLIENT
    RUNBOOK_UI --> API_CLIENT

    API_CLIENT <-->|"REST API"| MAIN
    WS_CLIENT <-->|"Live Events"| WS_API
    MAIN --> METRICS_API
    MAIN --> INCIDENT_API
    MAIN --> ANOMALY_API
    MAIN --> RAG_API
    MAIN --> RUNBOOK_API
    MAIN --> WS_API

    METRICS_API --> ANOMALY
    ANOMALY_API --> ANOMALY
    ANOMALY --> DETECTOR
    ANOMALY --> LOG_PARSER
    DETECTOR --> TRAINER
    ANOMALY --> INCIDENT_SERVICE

    INCIDENT_API --> INCIDENT_SERVICE
    INCIDENT_SERVICE --> ENGINE
    INCIDENT_SERVICE --> REMEDIATION
    INCIDENT_SERVICE --> WS_API
    REMEDIATION --> SQLITE

    RAG_API --> ENGINE
    RUNBOOK_API --> ENGINE

    ENGINE --> CHUNKER
    ENGINE --> EMBEDDINGS
    ENGINE --> RETRIEVER
    ENGINE --> RERANKER

    EMBEDDINGS --> CHROMA
    RETRIEVER --> CHROMA
    RERANKER --> GEMINI
    ENGINE --> GEMINI

    METRICS_API --> SQLITE
    INCIDENT_SERVICE --> SQLITE
    RUNBOOK_API --> SQLITE
    MAIN --> CONFIG
    MAIN --> SEED
    SQLITE --> MODELS

    classDef frontend fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef backend fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef detection fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef rag fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef storage fill:#e0e7ff,stroke:#4f46e5,color:#312e81

    class UI,ANALYTICS,INCIDENT_UI,CHAT,RUNBOOK_UI,WS_CLIENT,API_CLIENT frontend
    class MAIN,METRICS_API,INCIDENT_API,ANOMALY_API,RAG_API,RUNBOOK_API,WS_API backend
    class ANOMALY,DETECTOR,LOG_PARSER,TRAINER,INCIDENT_SERVICE,REMEDIATION detection
    class ENGINE,CHUNKER,EMBEDDINGS,RETRIEVER,RERANKER,GEMINI,CHROMA rag
    class SQLITE,MODELS,SEED,CONFIG storage
```

### Interactive
