<div align="center">

# CampusAssist AI
### Smart Campus Helpdesk & Knowledge Platform

**Team Elite** · **The Unforeseen | Chubb AI Case Competition** · **IIT Hyderabad (Elan & nVision 2027)**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Modular%20Monolith-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18%20%2B%20TypeScript-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)
![Gemini](https://img.shields.io/badge/Google%20Gemini-3.5%20Flash--Lite-4285F4?logo=google&logoColor=white)
![Tests](https://img.shields.io/badge/Pytest-20%2F20%20Passed-2ea44f)
![Vitest](https://img.shields.io/badge/Vitest-4%2F4%20Passed-2ea44f)

*A multi-campus, citation-grounded university helpdesk prototype combining Retrieval-Augmented Generation, smart department routing, and opt-in proactive deadline support.*

</div>

---

> **Prototype Scope Note:** CampusAssist AI is a **competition prototype** built for **The Unforeseen | Chubb AI Case Competition at IIT Hyderabad**. It is designed to demonstrate reliable, verifiable end-to-end workflows locally — not an enterprise production deployment. All pre-loaded PDFs in [`sample_documents/`](sample_documents/) are **clearly labelled synthetic demonstration documents** and do not represent actual university policy.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Our Solution](#our-solution)
- [Key Features & Priority Breakdown](#key-features--priority-breakdown)
- [User Roles](#user-roles)
- [AI-Powered RAG Architecture](#ai-powered-rag-architecture)
- [Smart Ticket Routing Workflow](#smart-ticket-routing-workflow)
- [Multi-Campus Isolation](#multi-campus-isolation)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Project Folder Structure](#project-folder-structure)
- [Installation & Local Setup](#installation--local-setup)
- [Environment Variables](#environment-variables)
- [Running the Demo Prototype](#running-the-demo-prototype)
- [Demo Accounts & Judge Walkthrough](#demo-accounts--judge-walkthrough)
- [Verified Testing Results](#verified-testing-results)
- [Performance Testing (Locust)](#performance-testing-locust)
- [Known Limitations & Future Roadmap](#known-limitations--future-roadmap)
- [Documentation Index](#documentation-index)
- [Team & Acknowledgements](#team--acknowledgements)

---

## Project Overview

Universities process thousands of repetitive student questions each semester regarding fee deadlines, hostel allotments, scholarship requirements, attendance corrections, course registration, examination schedules, marksheets, and transport passes. Information is fragmented across PDFs, circulars, and departmental emails.

**CampusAssist AI** centralizes approved campus documents into a single intelligent helpdesk that:

1. **Retrieves** information strictly from active, campus-specific university PDFs.
2. **Answers** concisely with **clickable source citations and exact page numbers**.
3. **Abstains honestly** when evidence is missing, expired, or conflicting — never inventing university policy.
4. **Routes** unresolved queries automatically to the appropriate university department as tracked support tickets.
5. **Surfaces** upcoming deadlines extracted from active notices via **opt-in** student reminders.

---

## Problem Statement

Students struggle with scattered university notices and slow email chains, while administrative departments spend significant manual effort answering the same policy questions repeatedly. Standard LLM chatbots are unsafe for university helpdesks because they can hallucinate deadlines, cite nonexistent policies, leak outdated circulars, or make unauthorized academic/financial decisions.

---

## Our Solution

CampusAssist AI enforces a **strictly grounded, human-in-the-loop architecture**:

- **Never fabricates policies, dates, or citations.**
- **Never makes independent eligibility, academic, financial-aid, or disciplinary decisions.**
- **Always separates verified answers (AI)** from **exceptions and disputes (Human Staff).**
- **Gracefully degrades** to verified extractive document excerpts if the Gemini API or retrieval layer experiences an outage.

---

## Key Features & Priority Breakdown

| Option | Weight | Capability | Status in Prototype |
| :--- | :---: | :--- | :--- |
| **Option A** | **60%** | **Retrieval-Grounded Answer Assistant** — PyMuPDF extraction, chunking, Gemini embeddings, hybrid search, strict synthesis prompt, clickable PDF citations, confidence abstention, conflict detection, document versioning & cache invalidation | ✅ Implemented & Verified |
| **Option B** | **30%** | **Query Classification & Smart Routing** — 9 university categories, configurable DB-backed keyword mappings, SLA configuration, ticket lifecycle, private internal staff notes, in-app notifications | ✅ Implemented & Verified |
| **Option C** | **10%** | **Proactive Student Support** — Automatic deadline extraction from active PDFs, opt-in reminders, dismissal controls | ✅ Implemented & Verified |

Additional platform features:
- Public SaaS landing page with interactive FAQ and product preview.
- Complete authentication UI: Login (with password visibility toggle), Student Registration, Forgot Password, and Reset Password.
- Real-time Admin Analytics dashboard powered by actual database records (Recharts).
- Admin **Department Mapping Editor** to create/edit routing keywords and SLA hours.
- Immutable campus-scoped audit logs for logins, uploads, versioning, and ticket actions.

---

## User Roles

| Role | Access Scope | Key Capabilities |
| :--- | :--- | :--- |
| **Student** | Own campus · Own conversations & tickets | Ask AI assistant, click PDF citations, submit/track tickets, view active documents, manage opt-in deadline reminders |
| **Department Staff** | Own campus · Own assigned department queue | View routed tickets, filter by status/priority, add **private internal notes** (hidden from students), respond & resolve |
| **Campus Admin** | Authorized campus only | Upload & version PDFs, archive expired docs, configure department routing keywords & SLA hours, manage users, view analytics & audit logs |

---

## AI-Powered RAG Architecture

```text
PDF Upload (Admin)
   │
   ▼  pymupdf (1-based page preservation)
Text Extraction & Cleaning
   │
   ▼  overlapping chunks (metadata: campus_id, dept, version, status, dates)
Embedding Generation
   ├── Live: Google Gemini gemini-embedding-001 (768 dims)
   └── Offline Fallback: Deterministic signed semantic-hash + domain synonyms
   │
   ▼
Storage (SQLite JSON vectors locally / PostgreSQL + pgvector in Docker)
   │
   ▼  Student Query
Campus-Isolated Hybrid Retrieval (Cosine Similarity + Lexical Overlap)
   ├── Excludes expired, archived, and superseded documents
   ├── Confidence Threshold Check → Abstain if below threshold
   └── Conflict Detection → Abstain if active docs contradict
   │
   ▼
Grounded Answer Synthesis
   ├── Live: Google Gemini gemini-3.5-flash-lite (strict anti-hallucination prompt)
   └── Graceful Fallback: Grounded extractive sentences + citations (degraded_mode: true)
   │
   ▼
Concise Answer + Clickable PDF Citations (Title, Version, Page #, Excerpt)
```

---

## Smart Ticket Routing Workflow

1. Student escalates an abstained chat response or creates a ticket directly.
2. Backend classifies the query across **9 categories** (*Accounts, Academics, Attendance, Hostel, Scholarships, Examinations, Transport, Admissions, General Administration*) using configurable department keywords.
3. Ticket receives a unique ID (`CA-YYYY-NNNNN`), priority, routing confidence score, original query context, and linked document references.
4. Both student and responsible department staff receive in-app notifications.
5. Staff manage lifecycle statuses (`pending → assigned → in_progress → resolved / rejected / reopened`) and can attach **private internal notes** that are stripped from student API responses.

---

## Multi-Campus Isolation

Every tenant-scoped table enforces a non-nullable `campus_id` foreign key:
`departments`, `users`, `documents`, `document_chunks`, `conversations`, `messages`, `tickets`, `ticket_comments`, `notifications`, `deadlines`, `audit_logs`, `user_preferences`, and `faq_cache`.

Isolation is enforced strictly at the **backend/database layer** — never just by frontend filtering:
- Cross-campus document listing, RAG retrieval, and PDF downloads return empty/`404`.
- Cross-campus ticket lookups by ID return `404`.
- Cache keys are prefixed by `campus_id` to prevent cross-tenant cache leakage.

---

## System Architecture

```mermaid
flowchart TB
    U[Student / Staff / Admin] --> FE["React 18 + TypeScript + Vite<br/>Tailwind CSS · TanStack Query"]
    FE -->|REST API + JWT Bearer| API["FastAPI Modular Monolith<br/>Security Headers · RBAC · Campus Isolation"]

    subgraph Services ["Backend Modules"]
        AUTH[auth.py]
        DOCS[documents.py + pymupdf]
        RAG[chat.py + Hybrid RAG]
        TKT[tickets.py + Classifier]
        DL[deadlines.py]
        ADM[admin.py + Audit Logs]
    end

    API --> Services
    RAG --> CACHE["In-Memory TTL Cache<br/>(Redis 7 in Docker)"]
    RAG --> GEM["Google Gemini API<br/>gemini-3.5-flash-lite & gemini-embedding-001"]
    RAG -.->|Fallback| FB["Deterministic Extractive Fallback"]
    Services --> DB["SQLite (Local Demo)<br/>PostgreSQL 16 + pgvector (Docker)"]
```

---

## Technology Stack

| Layer | Active Local Prototype | Production / Docker Config |
| :--- | :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite 6, Tailwind CSS, React Router v6, TanStack Query, Axios, Recharts, Lucide React, `react-markdown` + `remark-gfm` | Served via Nginx Alpine |
| **Backend** | Python 3.11, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.x, Alembic, `bcrypt`, `python-jose` (JWT), `python-multipart` | Same container image |
| **AI / Documents** | `google-genai` (`gemini-3.5-flash-lite` chat, `gemini-embedding-001` 768-dim embeddings), `pymupdf`, `numpy`, ReportLab (synthetic PDF generator) | Same |
| **Database & Cache** | SQLite (`campusassist.db`) + In-Memory TTL FAQ Cache | PostgreSQL 16 + `pgvector` + Redis 7 + Celery worker |
| **Testing & Load** | Pytest (20 tests), Vitest (4 tests), Locust 2.49.0 (10-user benchmark) | Playwright E2E planned |

---

## Project Folder Structure

```text
CampusAssist-AI/
├── backend/
│   ├── app/
│   │   ├── api/                 # auth, documents, chat, tickets, deadlines, admin routers
│   │   ├── core/                # config, security (JWT/bcrypt), deps (RBAC/audit), cache, rate_limit, celery
│   │   ├── database/            # SQLAlchemy engine & dialect-aware EmbeddingVector
│   │   ├── models/              # 14 campus-isolated ORM models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── documents/       # PyMuPDF extraction, chunking, versioning, deadline extraction
│   │   │   ├── rag/             # Gemini & fallback embeddings, LLM synthesis, hybrid retrieval
│   │   │   ├── routing/         # 9-category query classifier & department mapper
│   │   │   └── recommendations/ # Opt-in deadline recommendations
│   │   ├── main.py              # FastAPI app, security headers, CORS, error handlers
│   │   └── seed.py              # Synthetic PDF generator & multi-campus demo seeder
│   ├── alembic/                 # Migration environment + initial migration
│   ├── tests/                   # 20 automated Pytest tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/ui/       # Reusable badges, stat cards, utility helpers
│   │   ├── contexts/            # AuthContext (JWT lifecycle & logout)
│   │   ├── layouts/             # Role-aware AppLayout sidebar & notifications
│   │   ├── pages/               # Landing, Login, Register, Forgot/Reset Password
│   │   │   ├── student/         # Dashboard, AI Chat, Tickets, Deadlines, Documents
│   │   │   ├── staff/           # Department Ticket Queue
│   │   │   └── admin/           # Overview, Documents, Departments, Users, Audit Logs
│   │   ├── services/            # Axios client & protected PDF preview/download
│   │   ├── types/               # Shared TypeScript interfaces
│   │   └── utils.test.ts        # 4 Vitest unit tests
│   ├── Dockerfile
│   └── package.json
├── sample_documents/            # Clearly labelled synthetic university PDFs (demo data)
├── load_tests/                  # Locust script & verified CSV outputs
├── docs/                        # Architecture, API, Security, Testing, Performance, Demo Runbook
├── docker-compose.yml           # Optional PostgreSQL+pgvector, Redis, Celery, Nginx stack
├── start_demo.bat               # One-click Windows demo launcher
├── stop_demo.bat                # Stops local demo servers cleanly
├── reset_demo_data.bat          # Confirmation-gated reset of synthetic SQLite DB
├── .env.example                 # Placeholder environment template
└── PRODUCTION_READINESS_REPORT.md
```

---

## Installation & Local Setup

### Prerequisites
- **Python 3.11+**
- **Node.js 20+** and **npm**
- *(Optional)* Google Gemini API key (offline fallback works automatically without one)
- *(Optional)* Docker Desktop (only if running PostgreSQL + `pgvector` + Redis + Celery)

### Manual Setup

```bash
# 1. Clone the repository
git clone https://github.com/A-Sai-Suraj/Team_Elite.git
cd Team_Elite

# 2. Configure backend environment variables (placeholders only in .env.example)
cp .env.example backend/.env
# Edit backend/.env and add your GEMINI_API_KEY (optional)

# 3. Backend setup
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed

# 4. Frontend setup
cd ../frontend
npm install
```

---

## Environment Variables

See [`.env.example`](.env.example) for the complete template. Never commit `.env` files or real credentials.

| Variable | Example Placeholder | Description |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | `your-gemini-api-key-here` | Backend-only Google Gemini API key (optional; falls back cleanly offline) |
| `GEMINI_CHAT_MODEL` | `gemini-3.5-flash-lite` | Centralized Gemini chat model name |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` | Centralized Gemini embedding model name |
| `EMBEDDING_DIMENSION` | `768` | Vector dimension (`output_dimensionality`) |
| `SECRET_KEY` | `change-this-to-a-strong-random-64-char-secret` | JWT signing key |
| `DATABASE_URL` | `sqlite:///./campusassist.db` | Local SQLite default (or PostgreSQL URL for Docker) |
| `REDIS_URL` | `redis://localhost:6379/0` | Optional Redis cache (falls back to in-memory TTL cache) |
| `ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Explicit CORS origin allowlist |

---

## Running the Demo Prototype

### Windows One-Click Launch
```powershell
.\start_demo.bat
```
- **Web App:** `http://127.0.0.1:5173/`
- **Swagger API Docs:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/health`

To stop servers: `.\stop_demo.bat`  
To reset synthetic demo DB: `.\reset_demo_data.bat`

### Optional Docker Compose Stack
```bash
cp .env.example .env
# Add your GEMINI_API_KEY in .env
docker compose up --build
```

---

## Demo Accounts & Judge Walkthrough

These are **disposable synthetic demonstration accounts** (also available as one-click autofill buttons on the Login screen):

| Role | Campus | Email | Password |
| :--- | :--- | :--- | :--- |
| **Student** | Main Campus | `student@campusassist.edu` | `Student@123` |
| **Staff (Academic)** | Main Campus | `academics@campusassist.edu` | `Staff@123` |
| **Staff (Accounts)** | Main Campus | `accounts@campusassist.edu` | `Staff@123` |
| **Admin** | Main Campus | `admin@campusassist.edu` | `Admin@123` |
| **Student (Isolation Demo)** | North Campus | `student.north@campusassist.edu` | `Student@123` |

See the complete step-by-step 5–7 minute script in [`docs/DEMO_RUNBOOK.md`](docs/DEMO_RUNBOOK.md) and [`docs/COMPETITION_DEMO_GUIDE.md`](docs/COMPETITION_DEMO_GUIDE.md).

---

## Verified Testing Results

All results below were **actually executed** on the repository:

| Suite | Command | Result |
| :--- | :--- | :--- |
| **Backend (`pytest`)** | `cd backend && python -m pytest -v` | ✅ **20 passed in 69.43s** (0 failures, 0 PyMuPDF warnings) |
| **Frontend (`Vitest`)** | `cd frontend && npm test` | ✅ **4 passed (4)** in `1.46s` |
| **Production Build** | `cd frontend && npm run build` | ✅ Passed (`2,372 modules transformed`, 0 errors) |

Backend tests cover: authentication, RBAC, live Gemini RAG & citations, expired circular filtering, unsupported-query abstention, conflicting-document detection, Gemini-outage fallback, retrieval-failure handling, 6-category routing accuracy, ticket lifecycle, internal note privacy, document versioning & cache invalidation, multi-campus & cache-key isolation, security headers, password reset non-enumeration, invalid PDF rejection, and department CRUD.

---

## Performance Testing (Locust)

Executed headless against the **single-worker local SQLite + live Gemini server** (`load_tests/locustfile.py`):

| Run | Users | Duration | Requests | Failures | Req/s | Median | P95 | Exit Code |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `results_10u` | 10 | 15s | 71 | **0 (0.00%)** | 4.75 | 41 ms | 410 ms | `0` |
| `results_verified` | 10 | 10s | 46 | **0 (0.00%)** | 4.66 | 150 ms | 1,400 ms | `0` |

> **Honest Note on Caching:** In the 15s run, `POST /api/v1/chat/query` served repeated cached FAQs at **46 ms median** (`28 ms` min) vs. **`1,995 ms` max** on cold live Gemini API calls. Higher concurrency tiers (50–500 users) were **not** benchmarked on SQLite and should be tested against PostgreSQL + Redis in Docker before production sizing.

---

## Known Limitations & Future Roadmap

- **Local Prototype Storage:** Uses SQLite + in-memory TTL cache for zero-config reliability. PostgreSQL 16 + `pgvector`, Redis 7, and Celery are configured in `docker-compose.yml` for production scaling.
- **Simulated / Unconfigured Integrations:** Password reset returns a dev-mode token when `APP_ENV != "production"` (SMTP not configured locally). No live university ERP/LMS integrations.
- **Playwright E2E:** Not installed or executed in this environment.
- **Full Details:** See [`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md).

---

## Documentation Index

| Document | Description |
| :--- | :--- |
| [`docs/DEMO_RUNBOOK.md`](docs/DEMO_RUNBOOK.md) | 5–7 minute live jury demo sequence & troubleshooting |
| [`docs/COMPETITION_DEMO_GUIDE.md`](docs/COMPETITION_DEMO_GUIDE.md) | Scenarios A–G walkthrough |
| [`docs/PROTOTYPE_ARCHITECTURE.md`](docs/PROTOTYPE_ARCHITECTURE.md) | Local prototype vs. production roadmap |
| [`docs/architecture.md`](docs/architecture.md) | Full modular monolith & isolation design |
| [`docs/api_documentation.md`](docs/api_documentation.md) | Complete REST API reference |
| [`docs/TESTING_REPORT.md`](docs/TESTING_REPORT.md) | Verified Pytest & Vitest test log |
| [`docs/PERFORMANCE_REPORT.md`](docs/PERFORMANCE_REPORT.md) | Measured Locust CSV-backed benchmarks |
| [`docs/SECURITY_REPORT.md`](docs/SECURITY_REPORT.md) | RBAC, isolation, upload & header hardening |
| [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md) | Docker Compose & local deployment steps |
| [`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md) | Transparent prototype limitations |
| [`PRODUCTION_READINESS_REPORT.md`](PRODUCTION_READINESS_REPORT.md) | Consolidated engineering audit |

---

## Team & Acknowledgements

- **Team:** **Team Elite**
- **Competition:** **The Unforeseen | Chubb AI Case Competition** — Elan & nVision 2027, **Indian Institute of Technology Hyderabad**
- **Acknowledgements:** Thanks to the organizers of **The Unforeseen | Chubb** and **Elan & nVision 2027 (IIT Hyderabad)** for the problem statement, and to the open-source ecosystems behind FastAPI, React, SQLAlchemy, PyMuPDF, and Google Gemini.
