import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.rate_limit import enforce_chat_rate_limit
from app.database.session import get_db
from app.models.entities import Conversation, Message, User
from app.schemas.schemas import (
    ChatQueryRequest,
    ChatQueryResponse,
    Citation,
    ConversationOut,
    FeedbackRequest,
    MessageOut,
)
from app.services.rag.pipeline import run_rag_query

router = APIRouter(prefix="/chat", tags=["RAG Assistant"])


def _msg_to_out(msg: Message) -> MessageOut:
    raw_cits = []
    if msg.citations_json:
        try:
            raw_cits = json.loads(msg.citations_json)
        except Exception:
            raw_cits = []
    return MessageOut(
        id=msg.id,
        conversation_id=msg.conversation_id,
        role=msg.role,
        content=msg.content,
        citations=[Citation(**c) for c in raw_cits],
        retrieval_score=msg.retrieval_score,
        abstained=msg.abstained,
        conflict_detected=msg.conflict_detected,
        degraded_mode=msg.degraded_mode,
        suggested_department=msg.suggested_department,
        feedback=msg.feedback,
        feedback_comment=msg.feedback_comment,
        latency_ms=msg.latency_ms,
        created_at=msg.created_at,
    )


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Conversation)
        .filter(
            Conversation.user_id == current_user.id,
            Conversation.campus_id == current_user.campus_id,
            Conversation.is_archived == False,
        )
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    out = []
    for c in rows:
        count = db.query(Message).filter(Message.conversation_id == c.id).count()
        out.append(
            ConversationOut(
                id=c.id,
                title=c.title,
                campus_id=c.campus_id,
                user_id=c.user_id,
                is_archived=c.is_archived,
                message_count=count,
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
        )
    return out


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
def get_conversation_messages(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
        Conversation.campus_id == current_user.campus_id,
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.created_at.asc())
        .all()
    )
    return [_msg_to_out(m) for m in msgs]


@router.post("/query", response_model=ChatQueryResponse)
def ask_question(
    payload: ChatQueryRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enforce_chat_rate_limit(request, current_user.id)

    conv = None
    if payload.conversation_id:
        conv = db.query(Conversation).filter(
            Conversation.id == payload.conversation_id,
            Conversation.user_id == current_user.id,
            Conversation.campus_id == current_user.campus_id,
        ).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = payload.query.strip()[:60] + ("..." if len(payload.query.strip()) > 60 else "")
        conv = Conversation(
            campus_id=current_user.campus_id,
            user_id=current_user.id,
            title=title,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    user_msg = Message(
        conversation_id=conv.id,
        campus_id=current_user.campus_id,
        role="user",
        content=payload.query.strip(),
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    rag_result = run_rag_query(
        db,
        campus_id=current_user.campus_id,
        query=payload.query.strip(),
        use_cache=payload.use_cache,
    )

    assistant_msg = Message(
        conversation_id=conv.id,
        campus_id=current_user.campus_id,
        role="assistant",
        content=rag_result["answer"],
        citations_json=json.dumps(rag_result["citations"]),
        retrieval_score=rag_result["retrieval_score"],
        abstained=rag_result["abstained"],
        conflict_detected=rag_result["conflict_detected"],
        degraded_mode=rag_result["degraded_mode"],
        suggested_department=rag_result.get("suggested_department"),
        latency_ms=rag_result["latency_ms"],
    )
    conv.updated_at = datetime.now(timezone.utc)
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return ChatQueryResponse(
        conversation_id=conv.id,
        user_message=_msg_to_out(user_msg),
        assistant_message=_msg_to_out(assistant_msg),
        cache_hit=rag_result.get("cache_hit", False),
        provider_mode=rag_result.get("provider_mode", "unknown"),
    )


@router.post("/messages/{message_id}/feedback", response_model=MessageOut)
def submit_feedback(
    message_id: str,
    payload: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msg = (
        db.query(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .filter(
            Message.id == message_id,
            Conversation.user_id == current_user.id,
            Conversation.campus_id == current_user.campus_id,
        )
        .first()
    )
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found.")
    msg.feedback = payload.feedback
    msg.feedback_comment = payload.comment
    db.commit()
    db.refresh(msg)
    return _msg_to_out(msg)


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
        Conversation.campus_id == current_user.campus_id,
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    conv.is_archived = True
    db.commit()
    return {"message": "Conversation removed."}
