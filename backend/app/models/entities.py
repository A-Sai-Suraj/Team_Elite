import uuid
from datetime import datetime, timezone, date
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.config import settings
from app.database.session import Base, EmbeddingVector


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# 1. Campuses (Multi-campus isolation root)
class Campus(Base):
    __tablename__ = "campuses"

    id = Column(String(36), primary_key=True, default=_uuid)
    code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    city = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    departments = relationship("Department", back_populates="campus", cascade="all, delete-orphan")
    users = relationship("User", back_populates="campus")


# 2. Departments
class Department(Base):
    __tablename__ = "departments"
    __table_args__ = (
        UniqueConstraint("campus_id", "code", name="uq_department_campus_code"),
    )

    id = Column(String(36), primary_key=True, default=_uuid)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False)
    name = Column(String(160), nullable=False)
    description = Column(Text, nullable=True)
    email = Column(String(200), nullable=True)
    routing_keywords = Column(Text, nullable=True)  # comma-separated keywords
    sla_hours = Column(Integer, default=24, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    campus = relationship("Campus", back_populates="departments")


# 3. Users
class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uuid)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="RESTRICT"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(160), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(24), nullable=False, default="student", index=True)  # student | staff | admin
    roll_number = Column(String(64), nullable=True)
    program = Column(String(120), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    campus = relationship("Campus", back_populates="users")
    department = relationship("Department")


# 4. Documents
class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_campus_status", "campus_id", "status"),
        Index("ix_documents_version_group", "campus_id", "version_group_id"),
    )

    id = Column(String(36), primary_key=True, default=_uuid)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False, default=0)
    mime_type = Column(String(100), nullable=False, default="application/pdf")
    page_count = Column(Integer, nullable=False, default=0)
    version = Column(Integer, nullable=False, default=1)
    version_group_id = Column(String(36), nullable=False, default=_uuid)
    status = Column(String(24), nullable=False, default="active", index=True)  # active | expired | archived | superseded
    effective_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    summary = Column(Text, nullable=True)
    uploaded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    department = relationship("Department")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


# 5. Document Chunks (with pgvector embedding)
class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        Index("ix_chunks_campus_status", "campus_id", "status"),
        Index("ix_chunks_doc_page", "document_id", "page_number"),
    )

    id = Column(String(36), primary_key=True, default=_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    chunk_index = Column(Integer, nullable=False, default=0)
    page_number = Column(Integer, nullable=False, default=1)
    content = Column(Text, nullable=False)
    token_count = Column(Integer, nullable=False, default=0)
    version = Column(Integer, nullable=False, default=1)
    status = Column(String(24), nullable=False, default="active", index=True)
    effective_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    embedding = Column(EmbeddingVector(settings.EMBEDDING_DIMENSION), nullable=True)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    document = relationship("Document", back_populates="chunks")


# 6. Conversations
class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=_uuid)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False, default="New Conversation")
    is_archived = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")


# 7. Messages
class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=_uuid)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(16), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    citations_json = Column(Text, nullable=True)
    retrieval_score = Column(Float, nullable=True)
    abstained = Column(Boolean, default=False, nullable=False)
    conflict_detected = Column(Boolean, default=False, nullable=False)
    degraded_mode = Column(Boolean, default=False, nullable=False)
    suggested_department = Column(String(100), nullable=True)
    feedback = Column(String(16), nullable=True)  # up | down
    feedback_comment = Column(Text, nullable=True)
    latency_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    conversation = relationship("Conversation", back_populates="messages")


# 8. Tickets
class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        Index("ix_tickets_campus_status", "campus_id", "status"),
        Index("ix_tickets_campus_dept", "campus_id", "department_id"),
    )

    id = Column(String(36), primary_key=True, default=_uuid)
    ticket_number = Column(String(40), unique=True, nullable=False, index=True)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    student_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_to_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    message_id = Column(String(36), ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(64), nullable=False, default="General Administration")
    subject = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    priority = Column(String(16), nullable=False, default="medium")  # low | medium | high | urgent
    status = Column(String(24), nullable=False, default="pending", index=True)  # pending | assigned | in_progress | resolved | rejected | reopened
    context_json = Column(Text, nullable=True)
    document_refs_json = Column(Text, nullable=True)
    routing_confidence = Column(Float, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    last_routing_error = Column(Text, nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    department = relationship("Department")
    student = relationship("User", foreign_keys=[student_id])
    assigned_to = relationship("User", foreign_keys=[assigned_to_id])
    comments = relationship("TicketComment", back_populates="ticket", cascade="all, delete-orphan", order_by="TicketComment.created_at")


# 9. Ticket Comments
class TicketComment(Base):
    __tablename__ = "ticket_comments"

    id = Column(String(36), primary_key=True, default=_uuid)
    ticket_id = Column(String(36), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    body = Column(Text, nullable=False)
    is_internal = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="comments")
    author = relationship("User")


# 10. Notifications
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=_uuid)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(32), nullable=False, default="system")  # ticket | deadline | document | system
    related_id = Column(String(36), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 11. Deadlines (Option C: Proactive Student Support)
class Deadline(Base):
    __tablename__ = "deadlines"

    id = Column(String(36), primary_key=True, default=_uuid)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(Date, nullable=False, index=True)
    category = Column(String(64), nullable=False, default="General")
    required_documents_json = Column(Text, nullable=True)
    source_page = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    department = relationship("Department")
    document = relationship("Document")


# 12. Audit Logs
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=_uuid)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(String(64), nullable=True)
    details_json = Column(Text, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User")


# 13. User Preferences
class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    reminders_enabled = Column(Boolean, default=True, nullable=False)
    dismissed_deadline_ids_json = Column(Text, default="[]", nullable=False)
    reminder_enabled_deadline_ids_json = Column(Text, default="[]", nullable=False)
    email_notifications = Column(Boolean, default=False, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)


# 14. FAQ Cache (persistent mirror alongside Redis)
class FAQCache(Base):
    __tablename__ = "faq_cache"
    __table_args__ = (
        UniqueConstraint("campus_id", "query_hash", name="uq_faq_cache_campus_query"),
    )

    id = Column(String(36), primary_key=True, default=_uuid)
    campus_id = Column(String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True)
    query_hash = Column(String(64), nullable=False, index=True)
    normalized_query = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    citations_json = Column(Text, nullable=True)
    retrieval_score = Column(Float, nullable=True)
    source_document_ids_json = Column(Text, nullable=True)
    hit_count = Column(Integer, default=1, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
