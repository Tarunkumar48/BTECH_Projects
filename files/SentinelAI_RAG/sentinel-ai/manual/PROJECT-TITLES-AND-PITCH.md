# 🎯 Project Titles, Resume Positioning & Interview Pitch Guide

**Project**: SentinelAI — AI Incident Command Center & Self-Healing SRE Platform  
**Directory**: `sentinel-ai`  
**Classification**: Applied AI / RAG / Machine Learning / Distributed Systems SRE / Full Stack

---

## 🏆 Top Recommended Project Titles

Choose the title that best matches the specific role, job description, or company you are applying for:

### 1. 🏢 Enterprise & SRE Industry Titles *(Best for Top Product Companies: Google, AWS, Microsoft, Datadog, Netflix)*
*Sounds like an enterprise-grade platform built by an SRE/Platform Engineering team:*
- **`SentinelAI — Autonomous Incident Command & Self-Healing SRE Platform`** *(Top Recommendation)*
- **`PulseOps — Enterprise AIOps Engine for Automated Root-Cause Analysis and Self-Healing`**
- **`AutoHeal SRE — Real-Time Telemetry Anomaly Detection & Closed-Loop Remediation System`**
- **`ResilienceCore — Cloud-Native Observability & Autonomous Production Incident Mitigation Platform`**

### 2. 🔬 Applied AI & Machine Learning Titles *(Best for AI Engineer, LLM Ops, and RAG Specialist Roles)*
*Highlights the technical ML algorithms and architecture directly for technical screeners & ATS filters:*
- **`AIOps Copilot: Unsupervised Isolation Forest Anomaly Detection with Hybrid Vector RAG for DevOps`**
- **`RunbookRAG: Context-Grounded Semantic Retrieval & Automated Root-Cause Diagnosis Platform`**
- **`TelemetrySense: Multi-Dimensional Time-Series Anomaly Mining & RAG-Augmented Incident Triage`**
- **`Closed-Loop DevOps Agent: Semantic Runbook Vector Search, Dynamic Reranking, and Zero-Downtime Healing`**

### 3. 🚀 High-Velocity Startup & Full-Stack Titles *(Best for Fast-Growing Startups, FinTech, and Modern SaaS)*
*Punchy, modern, memorable product names:*
- **`SentinelOps — Event-Driven Incident Management Center with Live WebSocket Telemetry & AI Diagnosis`**
- **`KubeSentry — Cloud-Native Autonomous Incident Management & Self-Healing Gateway`**
- **`RootCause.io — Real-Time Anomaly Stream Processing & RAG-Driven Automated Recovery`**
- **`ZeroDown — Autonomous Microservice Incident Orchestration & Remediation Suite`**

### 4. 🎓 Academic, Capstone & Research Publication Style *(Best for College Submissions & Research Showcases)*
- **`A Hybrid Framework for Unsupervised Log Anomaly Detection and Vector-Retrieved Semantic Incident Remediation in Distributed Systems`**
- **`Closed-Loop AIOps: Combining Semi-Supervised Isolation Forests with Retrieval-Augmented Generation for Automated Incident Resolution`**

---

## 📄 Placement Resume Bullet Points (Copy & Paste Ready)

Add this project under your **Technical Projects** section on your resume:

```markdown
### SentinelAI — Autonomous Incident Command & Self-Healing SRE Platform
*Tech Stack: Python (FastAPI), Next.js 16 (React 19, Tailwind v4), Scikit-Learn (Isolation Forest), ChromaDB, Gemini 3.5 API, WebSockets, SQLite WAL*

- Engineered an enterprise AIOps platform that unifies real-time anomaly detection, semantic RAG-powered root-cause analysis, and automated one-click remediation to reduce Mean Time to Resolution (MTTR).
- Developed an unsupervised Isolation Forest ML model trained on multi-dimensional telemetry (error rates, p95 latency spikes, saturation) achieving real-time anomaly classification with sub-10ms inference.
- Implemented an end-to-end RAG diagnosis pipeline combining recursive chunking, ChromaDB vector indexing (with TF-IDF/cosine fallback), Jaccard re-ranking, and Google Gemini REST integration for hallucination-free runbook triage.
- Architected a reactive event-driven architecture using FastAPI WebSockets, streaming live anomaly alerts, timeline transitions, and system telemetry updates to a custom mission-violet Next.js dashboard.
- Built production-grade fault-containment mechanisms including SQLite Write-Ahead Logging (WAL) concurrency, structured exception sanitization, and automated rollback/pod-drain orchestration verified by a 30-suite E2E test harness.
```

---

## 🎙️ The 30-Second Interview Elevator Pitch

> *"When an interviewer says: **'Tell me about your favorite technical project.'***"*

> **Your Response:**  
> *"In production environments, incident triage is expensive—engineers waste critical minutes sifting through raw server logs and navigating 50-page internal wikis. I built **SentinelAI**, an autonomous incident command center that turns that entire workflow into a real-time, self-healing pipeline.*  
>  
> *Under the hood, an **Isolation Forest** model monitors incoming telemetry streams and flags anomalous spikes in error rates or latencies. When an anomaly triggers an incident, a **hybrid RAG pipeline** embeds the incident context, performs vector similarity search over operational runbooks using ChromaDB, reranks the best operational procedures, and generates grounded diagnostic steps using **Gemini** without hallucinations.*  
>  
> *The entire event loop is hooked into a **FastAPI WebSocket pub/sub engine** and a **Next.js 16 dashboard**, allowing on-call engineers to execute automated remediations—like traffic draining or pod scaling—with zero downtime in under 10 seconds. I also designed it with SRE-level fault tolerance, including SQLite WAL concurrency and pure REST fallbacks, covered by a 30-test automated suite."*

---

## 💡 Top 3 Technical Questions Interviewers Will Ask (& How to Answer)

### Q1: "Why did you choose an Isolation Forest instead of simple threshold alerts (e.g. CPU > 80%)?"
> **Answer:**  
> *"Simple static thresholds cause alert fatigue or miss subtle correlated failures—for example, CPU might be at normal 50%, but error rates and p95 latency spike simultaneously. Isolation Forest is an unsupervised tree-based algorithm that exploits the fact that anomalies are few and different, isolating them closer to the root of the tree. This allows SentinelAI to detect multi-dimensional anomalies without needing manually hardcoded thresholds or labeled historical incident data."*

### Q2: "How do you guarantee that the RAG model doesn't hallucinate dangerous shell commands during an active incident?"
> **Answer:**  
> *"We enforce strict context grounding at three levels:*  
> *1. **Strict Context Prompting**: The system prompt instructs Gemini to formulate diagnosis ONLY using the retrieved runbook context. If no matching runbook exists, it falls back to a deterministic triage protocol.*  
> *2. **Pre-filtering & Re-ranking**: We compute cosine similarity and apply a keyword/title boost to ensure only top-relevance runbook chunks are injected.*  
> *3. **Remediation Boundary Guards**: The AI never directly executes arbitrary bash commands; it selects from pre-registered, idempotent remediation actions (e.g. `restart_service`, `scale_pods`, `drain_traffic`, `rollback_release`) with explicit audit logs and human-in-the-loop overrides."*

### Q3: "How does the platform handle concurrency and prevent database locks during an incident avalanche?"
> **Answer:**  
> *"During an incident cascade, telemetry spikes cause concurrent read and write operations. Standard SQLite locks on concurrent writes. To make SentinelAI crash-proof, we enabled **Write-Ahead Logging (`PRAGMA journal_mode=WAL;`)**, set `PRAGMA busy_timeout = 30000;`, and set SQLite connect timeouts to 30s. This decouples readers from writers, ensuring zero database lock collisions even during continuous high-rate anomaly simulations."*
