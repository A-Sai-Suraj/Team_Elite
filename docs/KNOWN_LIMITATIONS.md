# CampusAssist AI — Known Limitations

This list transparently distinguishes what is **working locally**, what is **simulated for the competition demo**, and what is **outside prototype scope**.

## Prototype Simulations / Synthetic Data
- **Synthetic University Documents:** All pre-loaded PDFs in `sample_documents/` (fees, hostel, scholarships, attendance, exams, transport, expired 2025 circular, North Campus exclusive shuttle) are synthetic demonstration data, not real university policy.
- **Password Reset Email:** Uses signed time-limited reset tokens; because SMTP is not configured locally, `dev_reset_token` is returned only when `APP_ENV != "production"`.
- **University ERP / LMS Integrations:** No live connection to external student portals, payment gateways, or biometric attendance systems.

## Local Infrastructure Choices
- **Database:** Running on **SQLite** (`campusassist.db`) with JSON-encoded float embeddings for zero-config reliability. PostgreSQL + `pgvector` is configured in `docker-compose.yml` but not started locally because Docker Desktop is not running.
- **Caching & Jobs:** Running on **in-memory TTL cache** fallback rather than live Redis / Celery workers.
- **Single-Worker Dev Server:** Load testing was intentionally scoped to a realistic 10-user local benchmark (`0.00%` failures, `4.75 req/s` / `4.66 req/s`). Do not extrapolate single-worker SQLite metrics to thousands of concurrent users without benchmarking the Docker PostgreSQL + Redis stack.

## Automated Testing Gaps
- **Playwright Browser E2E:** Not installed or executed in this environment. Core API workflows are verified via 20 automated Pytest tests and 4 Vitest frontend tests.
- **Bundle Size Advisory:** Vite reports a chunk-size advisory (`>500 kB`) due to Recharts + Markdown libraries; build succeeds with zero errors.
