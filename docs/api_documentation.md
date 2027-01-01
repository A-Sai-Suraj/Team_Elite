# CampusAssist AI — API Documentation

Interactive Swagger UI is automatically served at `http://localhost:8000/docs`.

Base URL: `/api/v1`

## Health
- `GET /health` — Service status, database dialect, cache backend, LLM mode.

## Authentication (`/auth`)
- `GET /auth/campuses` — Public list of active campuses.
- `GET /auth/departments?campus_id=...` — Departments for a campus.
- `POST /auth/register` — Student self-registration (scoped to selected campus).
- `POST /auth/login` — Authenticate and receive JWT access token.
- `GET /auth/me` — Current authenticated user profile.
- `POST /auth/logout` — Logout endpoint.
- `POST /auth/password-reset/request` — Request signed reset token.
- `POST /auth/password-reset/confirm` — Confirm password reset.

## Documents (`/documents`)
- `GET /documents` — List/search documents (students see `active` only).
- `POST /documents/upload` *(admin)* — Multipart PDF upload, validation, extraction, chunking, embedding, optional `version_group_id` superseding, cache invalidation.
- `GET /documents/{id}` — Document metadata.
- `GET /documents/{id}/download` — Protected PDF stream (campus-isolated).
- `PATCH /documents/{id}` *(admin)* — Update metadata, status, validity dates (syncs chunks & invalidates cache).
- `DELETE /documents/{id}` *(admin)* — Archive document and remove from active retrieval.

## RAG Assistant (`/chat`)
- `POST /chat/query` — Submit question, retrieve grounded chunks, generate answer with citations.
- `GET /chat/conversations` — User's conversation history.
- `GET /chat/conversations/{id}/messages` — Messages in a conversation.
- `POST /chat/messages/{id}/feedback` — Submit thumbs up/down feedback.
- `DELETE /chat/conversations/{id}` — Soft-delete conversation.

## Tickets & Smart Routing (`/tickets`)
- `POST /tickets/classify` — Preview category, department, confidence, and priority.
- `POST /tickets` — Create and auto-route a support ticket with notifications.
- `GET /tickets` — Role & campus isolated ticket list with filters.
- `GET /tickets/{id}` — Ticket details and comments (internal notes hidden from students).
- `PATCH /tickets/{id}` — Update status, priority, assignee, or department.
- `POST /tickets/{id}/comments` — Add student/staff reply or internal staff note.

## Deadlines & Notifications
- `GET /deadlines` — Upcoming campus deadlines extracted from active PDFs.
- `POST /deadlines/{id}/reminder?enabled=true|false` — Opt-in/out deadline reminder.
- `POST /deadlines/{id}/dismiss?dismissed=true|false` — Dismiss recommendation.
- `GET /preferences` / `PATCH /preferences` — Notification preferences.
- `GET /notifications` — User notifications.
- `POST /notifications/{id}/read` / `POST /notifications/read-all` — Mark read.

## Administration (`/admin`) *(admin only)*
- `GET /admin/analytics` — Live DB metrics and Recharts-ready distributions.
- `GET /admin/users` / `POST /admin/users` / `PATCH /admin/users/{id}` — User management.
- `GET /admin/departments` / `PATCH /admin/departments/{id}` — Department routing keywords & SLA.
- `GET /admin/audit-logs` — Immutable campus audit trail.
