import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.entities import Deadline, Notification, User
from app.schemas.schemas import DeadlineOut, NotificationOut, PreferenceUpdateRequest
from app.services.recommendations.deadlines import get_or_create_preferences, list_student_deadlines

router = APIRouter(tags=["Deadlines & Notifications"])


@router.get("/deadlines", response_model=list[DeadlineOut])
def get_deadlines(
    include_dismissed: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_student_deadlines(db, current_user, include_dismissed=include_dismissed)


@router.post("/deadlines/{deadline_id}/reminder")
def toggle_deadline_reminder(
    deadline_id: str,
    enabled: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dl = db.query(Deadline).filter(
        Deadline.id == deadline_id, Deadline.campus_id == current_user.campus_id
    ).first()
    if not dl:
        raise HTTPException(status_code=404, detail="Deadline not found.")
    pref = get_or_create_preferences(db, current_user)
    ids = set(json.loads(pref.reminder_enabled_deadline_ids_json or "[]"))
    if enabled:
        ids.add(deadline_id)
        db.add(
            Notification(
                campus_id=current_user.campus_id,
                user_id=current_user.id,
                title=f"Reminder Enabled: {dl.title}",
                message=f"You opted in to reminders for the deadline on {dl.due_date.isoformat()}.",
                type="deadline",
                related_id=dl.id,
            )
        )
    else:
        ids.discard(deadline_id)
    pref.reminder_enabled_deadline_ids_json = json.dumps(sorted(ids))
    db.commit()
    return {"deadline_id": deadline_id, "reminder_enabled": enabled}


@router.post("/deadlines/{deadline_id}/dismiss")
def dismiss_deadline(
    deadline_id: str,
    dismissed: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dl = db.query(Deadline).filter(
        Deadline.id == deadline_id, Deadline.campus_id == current_user.campus_id
    ).first()
    if not dl:
        raise HTTPException(status_code=404, detail="Deadline not found.")
    pref = get_or_create_preferences(db, current_user)
    ids = set(json.loads(pref.dismissed_deadline_ids_json or "[]"))
    if dismissed:
        ids.add(deadline_id)
    else:
        ids.discard(deadline_id)
    pref.dismissed_deadline_ids_json = json.dumps(sorted(ids))
    db.commit()
    return {"deadline_id": deadline_id, "dismissed": dismissed}


@router.get("/preferences")
def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = get_or_create_preferences(db, current_user)
    return {
        "reminders_enabled": pref.reminders_enabled,
        "email_notifications": pref.email_notifications,
    }


@router.patch("/preferences")
def update_preferences(
    payload: PreferenceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = get_or_create_preferences(db, current_user)
    if payload.reminders_enabled is not None:
        pref.reminders_enabled = payload.reminders_enabled
    if payload.email_notifications is not None:
        pref.email_notifications = payload.email_notifications
    db.commit()
    return {
        "reminders_enabled": pref.reminders_enabled,
        "email_notifications": pref.email_notifications,
    }


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Notification)
        .filter(
            Notification.user_id == current_user.id,
            Notification.campus_id == current_user.campus_id,
        )
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id,
    ).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"message": "Marked as read"}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False,
    ).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked as read"}
