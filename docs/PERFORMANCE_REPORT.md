# CampusAssist AI — Performance & Load Testing Report

**Date:** 2027-01-01  
**Tool:** Locust `2.49.0` (headless)  
**Target:** `http://127.0.0.1:8000` (FastAPI + SQLite + in-memory TTL cache + live Gemini `gemini-3.5-flash-lite` / `gemini-embedding-001`)  
**Workload:** 10 concurrent users, spawn rate 2 users/s, duration 15 seconds (`load_tests/locustfile.py`).

## Measured Results (Actual Run)

| Method & Endpoint | Requests | Failures | Avg (ms) | Min (ms) | Max (ms) | Median (ms) | P95 (ms) | Req/s |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `POST /api/v1/auth/login` | 10 | 0 (0.00%) | 387 | 372 | 412 | 390 | 410 | 0.67 |
| `POST /api/v1/chat/query` | 29 | 0 (0.00%) | 228 | 28 | 1,995 | 46 | 1,900 | 1.94 |
| `GET /api/v1/deadlines` | 16 | 0 (0.00%) | 21 | 14 | 46 | 19 | 46 | 1.07 |
| `GET /api/v1/documents` | 10 | 0 (0.00%) | 38 | 17 | 84 | 24 | 84 | 0.67 |
| `GET /api/v1/tickets` | 6 | 0 (0.00%) | 15 | 12 | 16 | 16 | 16 | 0.40 |
| **Aggregated** | **71** | **0 (0.00%)** | **159** | **12** | **1,995** | **41** | **410** | **4.75** |

Raw CSV outputs saved in `load_tests/results_10u_*.csv` and `load_tests/results_verified_*.csv`.

### Verified Clean Exit Re-Run (10 users, 10s, `--only-summary`)
- **Exit Code:** `0` *(Confirmed earlier PowerShell code 1 was strictly caused by Locust logging `INFO` lines to `stderr`.)*
- **Aggregated:** `46 requests`, **`0 (0.00%)` failures**, **`4.66 req/s`**, median `150 ms`, avg `439 ms`, P95 `1,400 ms`.
- **`POST /api/v1/chat/query`:** `15 reqs`, `0` failures, median `160 ms`, min `59 ms`, max `840 ms`.

## Key Observations
- **Cache Effectiveness:** Cold live Gemini RAG calls peaked at `1,995 ms`, while cached identical queries served in `28–55 ms` (median **`46 ms`**) — a ~40× latency reduction for repetitive student FAQs.
- **Auth Latency:** `POST /api/v1/auth/login` averaged `387 ms` due to intentional `bcrypt` cost factor (12 rounds) on a single local process.
- **Zero Errors:** `0 / 71` failures (`0.00%` error rate) under 10 concurrent users.
- **Scope Note:** Higher concurrency tiers (50–500 users) were not benchmarked on this single-worker SQLite dev server; run against PostgreSQL + Redis + multi-worker Uvicorn/Gunicorn via Docker Compose before sizing production capacity.
