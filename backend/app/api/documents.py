import os
import uuid
from datetime import date
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, require_roles, write_audit_log
from app.database.session import get_db
from app.models.entities import Department, Document, DocumentChunk, User
from app.schemas.schemas import DocumentOut, DocumentUpdateRequest
from app.services.documents.processor import ingest_document, sync_document_status_to_chunks

router = APIRouter(prefix="/documents", tags=["Documents"])


def _doc_to_out(db: Session, doc: Document) -> DocumentOut:
    chunk_count = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).count()
    return DocumentOut(
        id=doc.id,
        campus_id=doc.campus_id,
        department_id=doc.department_id,
        department_name=doc.department.name if doc.department else None,
        title=doc.title,
        filename=doc.filename,
        file_size=doc.file_size,
        mime_type=doc.mime_type,
        page_count=doc.page_count,
        version=doc.version,
        version_group_id=doc.version_group_id,
        status=doc.status,
        effective_date=doc.effective_date,
        expiry_date=doc.expiry_date,
        summary=doc.summary,
        is_synthetic=doc.is_synthetic,
        chunk_count=chunk_count,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


@router.get("", response_model=list[DocumentOut])
def list_documents(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    department_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Document).filter(Document.campus_id == current_user.campus_id)
    if current_user.role == "student":
        # Students only see active documents
        q = q.filter(Document.status == "active")
    elif status_filter:
        q = q.filter(Document.status == status_filter)
    if department_id:
        q = q.filter(Document.department_id == department_id)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((Document.title.ilike(like)) | (Document.filename.ilike(like)))
    docs = q.order_by(Document.updated_at.desc()).all()
    return [_doc_to_out(db, d) for d in docs]


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(...),
    department_id: Optional[str] = Form(default=None),
    effective_date: Optional[str] = Form(default=None),
    expiry_date: Optional[str] = Form(default=None),
    summary: Optional[str] = Form(default=None),
    version_group_id: Optional[str] = Form(default=None),
    is_synthetic: bool = Form(default=False),
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    # Validate PDF file type and extension
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    if file.content_type and file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Invalid file MIME type. Expected application/pdf.")

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )
    if not content[:4] == b"%PDF":
        raise HTTPException(status_code=400, detail="File does not appear to be a valid PDF.")

    # Validate department belongs to admin's campus
    if department_id:
        dept = db.query(Department).filter(
            Department.id == department_id, Department.campus_id == current_user.campus_id
        ).first()
        if not dept:
            raise HTTPException(status_code=400, detail="Department not found in your campus.")

    # Determine version number & group
    eff_dt = date.fromisoformat(effective_date) if effective_date else date.today()
    exp_dt = date.fromisoformat(expiry_date) if expiry_date else None
    if exp_dt and exp_dt < eff_dt:
        raise HTTPException(status_code=400, detail="Expiry date cannot be earlier than effective date.")

    group_id = version_group_id or str(uuid.uuid4())
    supersede = False
    version = 1
    if version_group_id:
        existing_max = (
            db.query(Document)
            .filter(
                Document.campus_id == current_user.campus_id,
                Document.version_group_id == version_group_id,
            )
            .order_by(Document.version.desc())
            .first()
        )
        if existing_max:
            version = existing_max.version + 1
            supersede = True

    safe_name = f"{uuid.uuid4().hex}_{os.path.basename(filename)}"
    file_path = os.path.join(settings.upload_path, safe_name)
    with open(file_path, "wb") as f:
        f.write(content)

    doc = Document(
        campus_id=current_user.campus_id,
        department_id=department_id or None,
        title=title.strip(),
        filename=os.path.basename(filename),
        file_path=file_path,
        file_size=len(content),
        mime_type="application/pdf",
        version=version,
        version_group_id=group_id,
        status="active",
        effective_date=eff_dt,
        expiry_date=exp_dt,
        summary=summary,
        uploaded_by=current_user.id,
        is_synthetic=is_synthetic,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    chunk_count = ingest_document(db, doc, supersede_previous=supersede)
    db.refresh(doc)

    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="document.uploaded" if version == 1 else "document.version_uploaded",
        resource_type="document",
        resource_id=doc.id,
        details={
            "title": doc.title,
            "version": doc.version,
            "version_group_id": doc.version_group_id,
            "pages": doc.page_count,
            "chunks": chunk_count,
            "superseded_previous": supersede,
        },
        request=request,
    )
    return _doc_to_out(db, doc)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.campus_id == current_user.campus_id,
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return _doc_to_out(db, doc)


@router.get("/{document_id}/download")
def download_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.campus_id == current_user.campus_id,
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="PDF file missing on server storage.")
    return FileResponse(
        path=doc.file_path,
        media_type="application/pdf",
        filename=doc.filename,
    )


@router.patch("/{document_id}", response_model=DocumentOut)
def update_document(
    document_id: str,
    payload: DocumentUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.campus_id == current_user.campus_id,
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    changes = {}
    if payload.title is not None:
        doc.title = payload.title.strip()
        changes["title"] = doc.title
    if payload.status is not None:
        doc.status = payload.status
        changes["status"] = doc.status
    if payload.effective_date is not None:
        doc.effective_date = payload.effective_date
        changes["effective_date"] = str(doc.effective_date)
    if payload.expiry_date is not None:
        doc.expiry_date = payload.expiry_date
        changes["expiry_date"] = str(doc.expiry_date)
    if payload.department_id is not None:
        doc.department_id = payload.department_id
        changes["department_id"] = doc.department_id
    if payload.summary is not None:
        doc.summary = payload.summary

    db.commit()
    db.refresh(doc)
    sync_document_status_to_chunks(db, doc)

    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="document.updated",
        resource_type="document",
        resource_id=doc.id,
        details=changes,
        request=request,
    )
    return _doc_to_out(db, doc)


@router.delete("/{document_id}")
def archive_document(
    document_id: str,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.campus_id == current_user.campus_id,
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    doc.status = "archived"
    db.commit()
    sync_document_status_to_chunks(db, doc)
    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="document.archived",
        resource_type="document",
        resource_id=doc.id,
        details={"title": doc.title},
        request=request,
    )
    return {"message": "Document archived and removed from active retrieval."}
