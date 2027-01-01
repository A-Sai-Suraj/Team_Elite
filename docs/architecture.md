# CampusAssist AI — Architecture

## Modular Monolith Design

CampusAssist AI uses a clean **modular monolithic architecture** designed for reliability, easy deployment, and horizontal scalability without premature microservices overhead.

```
[ React + TypeScript + Vite + Tailwind ]
                 │  REST API + JWT Bearer
                 ▼
[ FastAPI Modular Monolith ]
  ├── api/auth.py          (JWT auth, RBAC, password reset)
  ├── api/documents.py     (PDF upload, versioning, preview/download)
  ├── api/chat.py          (RAG query, history, feedback)
  ├── api/tickets.py       (Smart routing, lifecycle, internal notes)
  ├── api/deadlines.py     (Option C deadlines, opt-in reminders, notifications)
  └── api/admin.py         (Real DB analytics, user/dept CRUD, audit logs)
                 │
    ┌────────────┼──────────────┐
    ▼            ▼              ▼
[ RAG Engine ] [ Cache ]    [ Celery Worker ]
  PyMuPDF       Redis /       Async PDF
  Chunking      Memory TTL    ingestion &
  Embeddings    + DB mirror   retries
  pgvector /    invalidation
  Hybrid score
    │
    ▼
[ PostgreSQL + pgvector ] (SQLite zero-config fallback for local dev/CI)
```

## Multi-Campus Isolation

Every tenant-scoped table includes a non-nullable `campus_id` foreign key:
`departments`, `users`, `documents`, `document_chunks`, `conversations`, `messages`, `tickets`, `ticket_comments`, `notifications`, `deadlines`, `audit_logs`, `user_preferences`, and `faq_cache`.

Authorization is enforced on every query using the authenticated user's `campus_id`, `role`, and `department_id`.

## Hallucination Prevention Layers

1. **Pre-retrieval filtering:** Excludes `expired`, `archived`, and `superseded` documents and chunks outside `[effective_date, expiry_date]`.
2. **Campus isolation:** Only chunks matching `current_user.campus_id` are scored.
3. **Confidence thresholding:** If the top hybrid relevance score falls below `RAG_SIMILARITY_THRESHOLD`, the system abstains and offers ticket escalation.
4. **Conflict detection:** If two active documents from the same version group or same department report conflicting dates/amounts with similar high relevance scores, the system abstains and flags a conflict.
5. **Grounded generation prompt:** Strict Gemini system prompt prohibiting outside policy invention and requiring inline `[Document Title, p. X]` citations.
6. **Graceful degradation:** If Gemini or Redis is unavailable, CampusAssist AI degrades safely without fabricating answers or falsely reporting success.
