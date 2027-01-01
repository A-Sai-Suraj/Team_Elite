import json
import random
import string
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, write_audit_log
from app.database.session import get_db
from app.models.entities import Department, Notification, Ticket, TicketComment, User
from app.schemas.schemas import (
    ClassifyQueryRequest,
    ClassifyQueryResponse,
    TicketCommentCreate,
    TicketCommentOut,
    TicketCreateRequest,
    TicketOut,
    TicketUpdateRequest,
)
from app.services.routing.classifier import classify_query

router = APIRouter(prefix="/tickets", tags=["Tickets & Smart Routing"])


def _generate_ticket_number() -> str:
    yr = datetime.now(timezone.utc).year
    suffix = "".join(random.choices(string.digits, k=5))
    return f"CA-{yr}-{suffix}"


def _ticket_to_out(ticket: Ticket, include_internal: bool = False) -> TicketOut:
    refs = []
    if ticket.document_refs_json:
        try:
            refs = json.loads(ticket.document_refs_json)
        except Exception:
            refs = []
    comments = []
    for c in ticket.comments:
        if c.is_internal and not include_internal:
            continue
        comments.append(
            TicketCommentOut(
                id=c.id,
                ticket_id=c.ticket_id,
                author_id=c.author_id,
                author_name=c.author.name if c.author else "System",
                author_role=c.author.role if c.author else "system",
                body=c.body,
                is_internal=c.is_internal,
                created_at=c.created_at,
            )
        )
    return TicketOut(
        id=ticket.id,
        ticket_number=ticket.ticket_number,
        campus_id=ticket.campus_id,
        department_id=ticket.department_id,
        department_name=ticket.department.name if ticket.department else None,
        student_id=ticket.student_id,
        student_name=ticket.student.name if ticket.student else None,
        student_email=ticket.student.email if ticket.student else None,
        assigned_to_id=ticket.assigned_to_id,
        assigned_to_name=ticket.assigned_to.name if ticket.assigned_to else None,
        conversation_id=ticket.conversation_id,
        category=ticket.category,
        subject=ticket.subject,
        description=ticket.description,
        priority=ticket.priority,
        status=ticket.status,
        routing_confidence=ticket.routing_confidence,
        document_refs=refs,
        comments=comments,
        resolved_at=ticket.resolved_at,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


def _check_ticket_access(ticket: Ticket, user: User) -> None:
    if ticket.campus_id != user.campus_id:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if user.role == "student" and ticket.student_id != user.id:
        raise HTTPException(status_code=403, detail="You can only access your own tickets.")
    if user.role == "staff" and ticket.department_id != user.department_id:
        raise HTTPException(status_code=403, detail="You can only access tickets assigned to your department.")


@router.post("/classify", response_model=ClassifyQueryResponse)
def classify_student_query(
    payload: ClassifyQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    departments = db.query(Department).filter(
        Department.campus_id == current_user.campus_id,
        Department.is_active == True,
    ).all()
    res = classify_query(payload.query, departments)
    return ClassifyQueryResponse(**res)


@router.post("", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    departments = db.query(Department).filter(
        Department.campus_id == current_user.campus_id,
        Department.is_active == True,
    ).all()

    routing_text = f"{payload.subject or ''} {payload.description}"
    classified = classify_query(routing_text, departments)

    target_dept_id = payload.department_id or classified["department_id"]
    if target_dept_id:
        dept = db.query(Department).filter(
            Department.id == target_dept_id,
            Department.campus_id == current_user.campus_id,
        ).first()
        if not dept:
            target_dept_id = classified["department_id"]

    subject = (payload.subject or payload.description.strip()[:80]).strip()
    category = payload.category or classified["category"]
    priority = payload.priority or classified["suggested_priority"]

    # Ensure unique ticket number
    tnum = _generate_ticket_number()
    while db.query(Ticket).filter(Ticket.ticket_number == tnum).first():
        tnum = _generate_ticket_number()

    ticket = Ticket(
        ticket_number=tnum,
        campus_id=current_user.campus_id,
        department_id=target_dept_id,
        student_id=current_user.id,
        conversation_id=payload.conversation_id,
        message_id=payload.message_id,
        category=category,
        subject=subject,
        description=payload.description.strip(),
        priority=priority,
        status="pending",
        context_json=json.dumps({"auto_classification": classified}),
        document_refs_json=json.dumps(payload.document_refs),
        routing_confidence=classified["confidence"],
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    # Notify student
    dept_label = ticket.department.name if ticket.department else category
    db.add(
        Notification(
            campus_id=current_user.campus_id,
            user_id=current_user.id,
            title=f"Ticket {ticket.ticket_number} Created",
            message=f"Your query has been routed to {dept_label}. Current status: Pending.",
            type="ticket",
            related_id=ticket.id,
        )
    )
    # Notify department staff members
    if target_dept_id:
        staff_users = db.query(User).filter(
            User.campus_id == current_user.campus_id,
            User.department_id == target_dept_id,
            User.role == "staff",
            User.is_active == True,
        ).all()
        for staff in staff_users:
            db.add(
                Notification(
                    campus_id=current_user.campus_id,
                    user_id=staff.id,
                    title=f"New Ticket {ticket.ticket_number}",
                    message=f"{current_user.name} submitted: {ticket.subject}",
                    type="ticket",
                    related_id=ticket.id,
                )
            )
    db.commit()

    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="ticket.created",
        resource_type="ticket",
        resource_id=ticket.id,
        details={"ticket_number": ticket.ticket_number, "category": category, "department_id": target_dept_id},
        request=request,
    )
    return _ticket_to_out(ticket, include_internal=current_user.role in ("admin", "staff"))


@router.get("", response_model=list[TicketOut])
def list_tickets(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = Query(default=None),
    department_id: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Ticket).filter(Ticket.campus_id == current_user.campus_id)

    if current_user.role == "student":
        q = q.filter(Ticket.student_id == current_user.id)
    elif current_user.role == "staff":
        q = q.filter(Ticket.department_id == current_user.department_id)
    elif department_id:
        q = q.filter(Ticket.department_id == department_id)

    if status_filter:
        q = q.filter(Ticket.status == status_filter)
    if priority:
        q = q.filter(Ticket.priority == priority)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((Ticket.subject.ilike(like)) | (Ticket.ticket_number.ilike(like)) | (Ticket.description.ilike(like)))

    tickets = q.order_by(Ticket.updated_at.desc()).all()
    include_internal = current_user.role in ("admin", "staff")
    return [_ticket_to_out(t, include_internal=include_internal) for t in tickets]


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    _check_ticket_access(ticket, current_user)
    return _ticket_to_out(ticket, include_internal=current_user.role in ("admin", "staff"))


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: str,
    payload: TicketUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    _check_ticket_access(ticket, current_user)

    if current_user.role == "student":
        # Students may only reopen a resolved ticket
        if payload.status != "reopened":
            raise HTTPException(status_code=403, detail="Students may only reopen resolved tickets.")
        ticket.status = "reopened"
        ticket.resolved_at = None
    else:
        if payload.status is not None:
            ticket.status = payload.status
            if payload.status == "resolved":
                ticket.resolved_at = datetime.now(timezone.utc)
            elif payload.status in ("in_progress", "assigned", "reopened"):
                if payload.status == "in_progress" and not ticket.assigned_to_id and current_user.role == "staff":
                    ticket.assigned_to_id = current_user.id
                if payload.status != "resolved":
                    ticket.resolved_at = None
        if payload.priority is not None:
            ticket.priority = payload.priority
        if payload.department_id is not None and current_user.role in ("admin", "staff"):
            dept = db.query(Department).filter(
                Department.id == payload.department_id,
                Department.campus_id == current_user.campus_id,
            ).first()
            if not dept:
                raise HTTPException(status_code=400, detail="Target department not found in your campus.")
            ticket.department_id = dept.id
        if payload.assigned_to_id is not None:
            ticket.assigned_to_id = payload.assigned_to_id

    ticket.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)

    # Notify student on status updates
    if current_user.role != "student" and payload.status is not None:
        db.add(
            Notification(
                campus_id=ticket.campus_id,
                user_id=ticket.student_id,
                title=f"Ticket {ticket.ticket_number} Updated",
                message=f"Status changed to '{ticket.status.replace('_', ' ').title()}'.",
                type="ticket",
                related_id=ticket.id,
            )
        )
        db.commit()

    write_audit_log(
        db,
        campus_id=current_user.campus_id,
        user_id=current_user.id,
        action="ticket.updated",
        resource_type="ticket",
        resource_id=ticket.id,
        details=payload.model_dump(exclude_none=True),
        request=request,
    )
    return _ticket_to_out(ticket, include_internal=current_user.role in ("admin", "staff"))


@router.post("/{ticket_id}/comments", response_model=TicketOut)
def add_ticket_comment(
    ticket_id: str,
    payload: TicketCommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    _check_ticket_access(ticket, current_user)

    is_internal = bool(payload.is_internal and current_user.role in ("admin", "staff"))
    comment = TicketComment(
        ticket_id=ticket.id,
        campus_id=ticket.campus_id,
        author_id=current_user.id,
        body=payload.body.strip(),
        is_internal=is_internal,
    )
    db.add(comment)
    ticket.updated_at = datetime.now(timezone.utc)
    if current_user.role == "staff" and ticket.status == "pending" and not is_internal:
        ticket.status = "in_progress"
        ticket.assigned_to_id = ticket.assigned_to_id or current_user.id

    if current_user.role != "student" and not is_internal:
        db.add(
            Notification(
                campus_id=ticket.campus_id,
                user_id=ticket.student_id,
                title=f"Reply on {ticket.ticket_number}",
                message=f"{current_user.name} replied to your ticket.",
                type="ticket",
                related_id=ticket.id,
            )
        )
    db.commit()
    db.refresh(ticket)
    return _ticket_to_out(ticket, include_internal=current_user.role in ("admin", "staff"))
