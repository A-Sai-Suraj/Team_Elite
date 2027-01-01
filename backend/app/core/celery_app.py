import logging
from celery import Celery
from app.core.config import settings

logger = logging.getLogger("campusassist.celery")

celery_app = Celery(
    "campusassist",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_acks_late=True,
    task_default_retry_delay=15,
)


@celery_app.task(bind=True, max_retries=3)
def async_ingest_document(self, document_id: str, supersede_previous: bool = False):
    """Background task to extract, chunk, embed, and index a PDF document."""
    from app.database.session import SessionLocal
    from app.models.entities import Document
    from app.services.documents.processor import ingest_document

    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            return {"status": "not_found", "document_id": document_id}
        chunks = ingest_document(db, doc, supersede_previous=supersede_previous)
        return {"status": "indexed", "document_id": document_id, "chunks": chunks}
    except Exception as exc:
        logger.error("Background ingestion failed for %s: %s", document_id, exc)
        raise self.retry(exc=exc)
    finally:
        db.close()
