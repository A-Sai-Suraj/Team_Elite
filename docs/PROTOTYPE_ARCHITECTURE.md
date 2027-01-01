# CampusAssist AI — Prototype Architecture

This document summarizes the **local competition prototype** running today versus the **future production roadmap**.

## Local Prototype Architecture (Active)

```
┌─────────────────────────────────────────────────────────┐
│  React 18 + TypeScript + Vite + Tailwind CSS (:5173)    │
│  Landing Page │ Student │ Staff │ Admin │ Auth Flows    │
└──────────────────────────┬──────────────────────────────┘
                           │ REST API + JWT Bearer (Vite proxy)
                           ▼
┌─────────────────────────────────────────────────────────┐
│  FastAPI Modular Monolith (:8000)                       │
│  auth │ documents │ chat │ tickets │ deadlines │ admin  │
│  Security Headers │ Rate Limiting │ Campus Isolation    │
└──────┬───────────────────┬──────────────────┬───────────┘
       │                   │                  │
       ▼                   ▼                  ▼
  SQLAlchemy ORM     In-Memory TTL     Google Gemini API
  SQLite DB          FAQ Cache         gemini-3.5-flash-lite
  (14 tables)        (campus-scoped)   gemini-embedding-001
                                       + Offline Fallback
```

## Core Design Principles
- **Grounded Answers Only (Option A):** `pymupdf` extracts PDF text with page numbers → overlapping chunks → 768-dim embeddings → hybrid cosine + lexical retrieval filtered by `campus_id`, `status == "active"`, and `[effective_date, expiry_date]` → confidence threshold abstention + conflict detection → grounded Gemini answer with inline citations.
- **Smart Human-in-the-Loop Routing (Option B):** Unresolved queries are classified across 9 university categories using editable DB keywords and routed to department queues with private internal staff notes.
- **Proactive Support (Option C):** Deadlines extracted from active PDFs appear on the student dashboard with strictly opt-in reminders.

## Future Production Roadmap (Configured, Not Active Locally)
- **PostgreSQL 16 + `pgvector`:** Native vector similarity search (`VECTOR(768)` column already supported via `EmbeddingVector` type decorator) + Alembic migration (`abd635e9ba58_initial_schema.py`).
- **Redis 7 + Celery Workers:** Distributed FAQ caching, distributed rate limiting, and async background PDF ingestion.
- **SMTP Email Delivery:** Real email dispatch for password resets and approaching deadline reminders.
- **HTTPS / Reverse Proxy:** TLS termination and production secret rotation via Docker Compose / cloud secrets manager.
