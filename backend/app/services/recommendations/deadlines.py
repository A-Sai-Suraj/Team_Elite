import json
from datetime import date
from sqlalchemy.orm import Session

from app.models.entities import Deadline, User, UserPreference


def get_or_create_preferences(db: Session, user: User) -> UserPreference:
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not pref:
        pref = UserPreference(
            user_id=user.id,
            campus_id=user.campus_id,
            reminders_enabled=True,
            dismissed_deadline_ids_json="[]",
            reminder_enabled_deadline_ids_json="[]",
            email_notifications=False,
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def list_student_deadlines(
    db: Session,
    user: User,
    include_dismissed: bool = False,
) -> list[dict]:
    pref = get_or_create_preferences(db, user)
    dismissed_ids = set(json.loads(pref.dismissed_deadline_ids_json or "[]"))
    reminder_ids = set(json.loads(pref.reminder_enabled_deadline_ids_json or "[]"))

    today = date.today()
    rows = (
        db.query(Deadline)
        .filter(
            Deadline.campus_id == user.campus_id,
            Deadline.is_active == True,
        )
        .order_by(Deadline.due_date.asc())
        .all()
    )
    out = []
    for dl in rows:
        is_dismissed = dl.id in dismissed_ids
        if is_dismissed and not include_dismissed:
            continue
        days_rem = (dl.due_date - today).days
        req_docs = []
        try:
            req_docs = json.loads(dl.required_documents_json or "[]")
        except Exception:
            req_docs = []
        out.append(
            {
                "id": dl.id,
                "campus_id": dl.campus_id,
                "department_id": dl.department_id,
                "department_name": dl.department.name if dl.department else None,
                "document_id": dl.document_id,
                "document_title": dl.document.title if dl.document else None,
                "title": dl.title,
                "description": dl.description,
                "due_date": dl.due_date,
                "days_remaining": days_rem,
                "category": dl.category,
                "required_documents": req_docs,
                "source_page": dl.source_page,
                "reminder_enabled": dl.id in reminder_ids,
                "dismissed": is_dismissed,
                "is_active": dl.is_active,
            }
        )
    return out
