from datetime import date, datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# --- Auth & Users ---
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=4)


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    campus_id: str
    role: Literal["student", "staff", "admin"] = "student"
    department_id: Optional[str] = None
    roll_number: Optional[str] = None
    program: Optional[str] = None


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6, max_length=128)


class CampusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    code: str
    name: str
    city: Optional[str] = None
    is_active: bool


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    campus_id: str
    code: str
    name: str
    description: Optional[str] = None
    email: Optional[str] = None
    routing_keywords: Optional[str] = None
    sla_hours: int
    is_active: bool


class DepartmentCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=160)
    description: Optional[str] = None
    email: Optional[str] = None
    routing_keywords: Optional[str] = None
    sla_hours: int = Field(default=24, ge=1, le=720)
    is_active: bool = True


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    email: Optional[str] = None
    routing_keywords: Optional[str] = None
    sla_hours: Optional[int] = None
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    email: str
    role: str
    campus_id: str
    department_id: Optional[str] = None
    roll_number: Optional[str] = None
    program: Optional[str] = None
    is_active: bool
    campus_name: Optional[str] = None
    department_name: Optional[str] = None
    created_at: datetime


class UserAdminCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: Literal["student", "staff", "admin"] = "student"
    department_id: Optional[str] = None
    roll_number: Optional[str] = None
    program: Optional[str] = None


class UserAdminUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[Literal["student", "staff", "admin"]] = None
    department_id: Optional[str] = None
    is_active: Optional[bool] = None


# --- Documents ---
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    campus_id: str
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    title: str
    filename: str
    file_size: int
    mime_type: str
    page_count: int
    version: int
    version_group_id: str
    status: str
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    summary: Optional[str] = None
    is_synthetic: bool
    chunk_count: int = 0
    created_at: datetime
    updated_at: datetime


class DocumentUpdateRequest(BaseModel):
    title: Optional[str] = None
    status: Optional[Literal["active", "expired", "archived", "superseded"]] = None
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    department_id: Optional[str] = None
    summary: Optional[str] = None


# --- Chat & RAG ---
class Citation(BaseModel):
    document_id: str
    document_title: str
    filename: str
    page_number: int
    excerpt: str
    score: float
    status: str
    version: int
    effective_date: Optional[str] = None
    expiry_date: Optional[str] = None
    download_url: str


class ChatQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=2000)
    conversation_id: Optional[str] = None
    use_cache: bool = True


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    conversation_id: str
    role: str
    content: str
    citations: list[Citation] = []
    retrieval_score: Optional[float] = None
    abstained: bool = False
    conflict_detected: bool = False
    degraded_mode: bool = False
    suggested_department: Optional[str] = None
    feedback: Optional[str] = None
    feedback_comment: Optional[str] = None
    latency_ms: Optional[int] = None
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    campus_id: str
    user_id: str
    is_archived: bool
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class ChatQueryResponse(BaseModel):
    conversation_id: str
    user_message: MessageOut
    assistant_message: MessageOut
    cache_hit: bool = False
    provider_mode: str


class FeedbackRequest(BaseModel):
    feedback: Literal["up", "down"]
    comment: Optional[str] = None


# --- Tickets & Routing ---
class TicketCreateRequest(BaseModel):
    subject: Optional[str] = Field(default=None, max_length=255)
    description: str = Field(..., min_length=5, max_length=4000)
    conversation_id: Optional[str] = None
    message_id: Optional[str] = None
    department_id: Optional[str] = None
    category: Optional[str] = None
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    document_refs: list[dict[str, Any]] = []


class TicketUpdateRequest(BaseModel):
    status: Optional[Literal["pending", "assigned", "in_progress", "resolved", "rejected", "reopened"]] = None
    priority: Optional[Literal["low", "medium", "high", "urgent"]] = None
    department_id: Optional[str] = None
    assigned_to_id: Optional[str] = None


class TicketCommentCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=3000)
    is_internal: bool = False


class TicketCommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    ticket_id: str
    author_id: Optional[str] = None
    author_name: Optional[str] = None
    author_role: Optional[str] = None
    body: str
    is_internal: bool
    created_at: datetime


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    ticket_number: str
    campus_id: str
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    student_id: str
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    assigned_to_id: Optional[str] = None
    assigned_to_name: Optional[str] = None
    conversation_id: Optional[str] = None
    category: str
    subject: str
    description: str
    priority: str
    status: str
    routing_confidence: Optional[float] = None
    document_refs: list[dict[str, Any]] = []
    comments: list[TicketCommentOut] = []
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ClassifyQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=2000)


class ClassifyQueryResponse(BaseModel):
    category: str
    department_id: Optional[str] = None
    department_name: str
    confidence: float
    suggested_priority: str
    matched_keywords: list[str] = []


# --- Deadlines & Preferences (Option C) ---
class DeadlineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    campus_id: str
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    document_id: Optional[str] = None
    document_title: Optional[str] = None
    title: str
    description: Optional[str] = None
    due_date: date
    days_remaining: int = 0
    category: str
    required_documents: list[str] = []
    source_page: Optional[int] = None
    reminder_enabled: bool = False
    dismissed: bool = False
    is_active: bool = True


class PreferenceUpdateRequest(BaseModel):
    reminders_enabled: Optional[bool] = None
    email_notifications: Optional[bool] = None


# --- Notifications ---
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    message: str
    type: str
    related_id: Optional[str] = None
    is_read: bool
    created_at: datetime


# --- Audit Logs ---
class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    campus_id: str
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: dict[str, Any] = {}
    ip_address: Optional[str] = None
    created_at: datetime


# --- Analytics ---
class DepartmentMetric(BaseModel):
    department: str
    queries: int
    tickets: int
    resolved: int


class AdminAnalyticsOut(BaseModel):
    total_students: int
    total_queries: int
    ai_answered_queries: int
    unresolved_queries: int
    answer_rate_pct: float
    total_tickets: int
    resolved_tickets: int
    pending_tickets: int
    total_documents: int
    active_documents: int
    avg_response_time_ms: float
    department_distribution: list[DepartmentMetric]
    ticket_status_breakdown: dict[str, int]
    cache_backend: str
    llm_mode: str
