import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api import admin, auth, chat, deadlines, documents, tickets
from app.core.cache import cache_service
from app.core.config import settings
from app.database.session import init_db
from app.services.rag.embeddings import embedding_service
from app.services.rag.llm import llm_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("campusassist.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s (%s)...", settings.APP_NAME, settings.APP_ENV)
    init_db()
    if settings.APP_ENV != "testing":
        try:
            from app.seed import seed_if_empty

            seed_if_empty()
        except Exception as exc:
            logger.warning("Seed check skipped or failed: %s", exc)
    yield
    logger.info("Shutting down %s.", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    description="Smart Campus Helpdesk & Knowledge Platform — RAG, Smart Routing & Proactive Support",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error("Database error on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=503,
        content={
            "detail": "The database service is temporarily unavailable. Please try again shortly.",
            "error_type": "database_unavailable",
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected internal error occurred. Our team has been notified.",
            "error_type": "internal_error",
        },
    )


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "database_dialect": "sqlite" if settings.is_sqlite else "postgresql+pgvector",
        "cache_backend": cache_service.backend_name,
        "embedding_mode": embedding_service.mode,
        "llm_mode": llm_service.mode,
        "gemini_configured": settings.is_gemini_configured,
    }


# Register modular API routers
prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(documents.router, prefix=prefix)
app.include_router(chat.router, prefix=prefix)
app.include_router(tickets.router, prefix=prefix)
app.include_router(deadlines.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)
