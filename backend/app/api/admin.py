import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.cache import cache_service
from app.core.deps import require_roles, write_audit_log
from app.core.security import hash_password
from app.database.session import get_db
from app.models.entities import (
    AuditLog,
    Department,
    Document,
    Message,
    Ticket,
    User,
)
from app.schemas.schemas import (
    AdminAnalyticsOut,
    AuditLogOut,
    DepartmentCreate,
    DepartmentMetric,
    DepartmentOut,
    DepartmentUpdate,
    UserAdminCreate,
    UserAdminUpdate,
    UserOut,
)
from app.services.rag.llm import llm_service

router = APIRouter(prefix="/admin", tags=["Administration"])


def _user_out(u: User) -> UserOut:
    return UserOut(
        id=u.id,
        name=u.name,
        email=u.email,
        role=u.role,
        campus_id=u.campus_id,
        department_id=u.department_id,
        roll_number=u.roll_number,
        program=u.program,
        is_active=u.is_active,
        campus_name=u.campus.name if u.campus else None,
        department_name=u.department.name if u.department else None,
        created_at=u.created_at,
    )


@router.get("/analytics", response_model=AdminAnalyticsOut)
def get_analytics(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    cid = current_user.campus_id
    total_students = db.query(User).filter(User.campus_id == cid, User.role == "student").count()

    assistant_msgs = db.query(Message).filter(Message.campus_id == cid, Message.role == "assistant").all()
    total_queries = len(assistant_msgs)
    unresolved_queries = sum(1 for m in assistant_msgs if m.abstained)
    ai_answered_queries = total_queries - unresolved_queries
    answer_rate = round((ai_answered_queries / total_queries * 100.0), 1) if total_queries else 0.0
    latencies = [m.latency_ms for m in assistant_msgs if m.latency_ms is not None]
    avg_latency = round(sum(latencies) / len(latencies), 1) if latencies else 0.0

    tickets = db.query(Ticket).filter(Ticket.campus_id == cid).all()
    total_tickets = len(tickets)
    resolved_tickets = sum(1 for t in tickets if t.status == "resolved")
    pending_tickets = sum(1 for t in tickets if t.status in ("pending", "assigned", "reopened"))

    status_breakdown: dict[str, int] = {}
    for t in tickets:
        status_breakdown[t.status] = status_breakdown.get(t.status, 0) + 1

    total_docs = db.query(Document).filter(Document.campus_id == cid).count()
    active_docs = db.query(Document).filter(Document.campus_id == cid, Document.status == "active").count()

    departments = db.query(Department).filter(Department.campus_id == cid).order_by(Department.name.asc()).all()
    dept_metrics: list[DepartmentMetric] = []
    for d in departments:
        q_count = sum(1 for m in assistant_msgs if (m.suggested_department or "").lower() == d.name.lower())
        t_rows = [t for t in tickets if t.department_id == d.id]
        r_count = sum(1 for t in t_rows if t.status == "resolved")
        dept_metrics.append(
            DepartmentMetric(
                department=d.name,
                queries=q_count,
                tickets=len(t_rows),
                resolved=r_count,
            )
        )

    return AdminAnalyticsOut(
        total_students=total_students,
        total_queries=total_queries,
        ai_answered_queries=ai_answered_queries,
        unresolved_queries=unresolved_queries,
        answer_rate_pct=answer_rate,
        total_tickets=total_tickets,
        resolved_tickets=resolved_tickets,
        pending_tickets=pending_tickets,
        total_documents=total_docs,
        active_documents=active_docs,
        avg_response_time_ms=avg_latency,
        department_distribution=dept_metrics,
        ticket_status_breakdown=status_breakdown,
        cache_backend=cache_service.backend_name,
        llm_mode=llm_service.mode,
    )


@router.get("/users", response_model=list[UserOut])
def list_users(
    role: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    q = db.query(User).filter(User.campus_id == current_user.campus_id)
    if role:
        q = q.filter(User.role == role)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((User.name.ilike(like)) | (User.email.ilike(like)))
    return [_user_out(u) for u in q.order_by(User.created_at.desc()).all()]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserAdminCreate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower().strip()).first():
        raise HTTPException(status_code=400, detail="Email already exists.")
    if payload.department_id:
        dept = db.query(Department).filter(
            Department.id == payload.department_id,
            Department.campus_id == current_user.campus_id,
        ).first()
        if not dept:
            raise HTTPException(status_code=400, detail="Department not found in your campus.")

    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        campus_id=current_user.campus_id,
        department_id=payload.department_id,
        roll_number=payload.roll_number,
        program=payload.program,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="user.created",
        resource_type="user",
        resource_id=user.id,
        details={"email": user.email, "role": user.role},
        request=request,
    )
    return _user_out(user)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    payload: UserAdminUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.id == user_id, User.campus_id == current_user.campus_id
    ).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.role is not None:
        user.role = payload.role
    if payload.department_id is not None:
        user.department_id = payload.department_id
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)

    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="user.updated",
        resource_type="user",
        resource_id=user.id,
        details=payload.model_dump(exclude_none=True),
        request=request,
    )
    return _user_out(user)


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return (
        db.query(Department)
        .filter(Department.campus_id == current_user.campus_id)
        .order_by(Department.name.asc())
        .all()
    )


@router.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    existing = (
        db.query(Department)
        .filter(Department.campus_id == current_user.campus_id, Department.code == code)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail=f"Department code '{code}' already exists in your campus.")
    dept = Department(
        campus_id=current_user.campus_id,
        code=code,
        name=payload.name.strip(),
        description=payload.description,
        email=payload.email,
        routing_keywords=payload.routing_keywords,
        sla_hours=payload.sla_hours,
        is_active=payload.is_active,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="department.created",
        resource_type="department",
        resource_id=dept.id,
        details={"code": dept.code, "name": dept.name},
        request=request,
    )
    return dept


@router.patch("/departments/{department_id}", response_model=DepartmentOut)
def update_department(
    department_id: str,
    payload: DepartmentUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    dept = db.query(Department).filter(
        Department.id == department_id,
        Department.campus_id == current_user.campus_id,
    ).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(dept, k, v)
    db.commit()
    db.refresh(dept)
    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="department.updated",
        resource_type="department",
        resource_id=dept.id,
        details=payload.model_dump(exclude_none=True),
        request=request,
    )
    return dept


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    action: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog).filter(AuditLog.campus_id == current_user.campus_id)
    if action:
        q = q.filter(AuditLog.action.ilike(f"%{action}%"))
    rows = q.order_by(AuditLog.created_at.desc()).limit(limit).all()
    out = []
    for r in rows:
        details = {}
        try:
            details = json.loads(r.details_json or "{}")
        except Exception:
            details = {}
        out.append(
            AuditLogOut(
                id=r.id,
                campus_id=r.campus_id,
                user_id=r.user_id,
                user_name=r.user.name if r.user else "System",
                action=r.action,
                resource_type=r.resource_type,
                resource_id=r.resource_id,
                details=details,
                ip_address=r.ip_address,
                created_at=r.created_at,
            )
        )
    return out
