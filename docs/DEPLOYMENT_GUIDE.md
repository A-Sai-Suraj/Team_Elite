# CampusAssist AI — Deployment Guide

## Option 1: Docker Compose (Recommended for Production / PostgreSQL + pgvector + Redis + Celery)

### Prerequisites
- Docker Engine / Docker Desktop running
- Valid Google Gemini API key

### Steps
```bash
cd CampusAssist-AI
cp .env.example .env
```
Edit `.env` and set:
- `APP_ENV=production`
- `SECRET_KEY=<strong-random-64-char-secret>`
- `GEMINI_API_KEY=<your-backend-gemini-key>`
- `GEMINI_CHAT_MODEL=gemini-3.5-flash-lite`
- `GEMINI_EMBEDDING_MODEL=gemini-embedding-001`
- `ALLOWED_ORIGINS=https://your-domain.edu`

Start all services:
```bash
docker compose up --build -d
```

Run database migrations inside the backend container:
```bash
docker compose exec backend alembic upgrade head
```

Seed synthetic demonstration data (optional, for demos only):
```bash
docker compose exec backend python -m app.seed
```

Verify health:
```bash
curl http://localhost:8000/health
```

## Option 2: Local Development (Zero Docker Required)

```powershell
# Terminal 1 — Backend
cd "CampusAssist-AI/backend"
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend
cd "CampusAssist-AI/frontend"
npm run dev -- --host 127.0.0.1 --port 5173
```

## Verification Commands
```powershell
# Backend tests
cd "CampusAssist-AI/backend"
.\.venv\Scripts\python.exe -m pytest -v

# Frontend tests & production build
cd "CampusAssist-AI/frontend"
npm test
npm run build

# Locust load test (headless)
cd "CampusAssist-AI/backend"
.\.venv\Scripts\locust.exe -f ..\load_tests\locustfile.py --host http://127.0.0.1:8000 --headless -u 10 -r 2 -t 20s
```
