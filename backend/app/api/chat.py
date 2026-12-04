import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import Conversation, Message, User
from app.schemas.schemas import ChatRequest, ChatResponse
from app.core.security import get_current_user
from app.core.rate_limit import rate_limit
from app.services.chat_service import answer_chat

router = APIRouter(prefix="/api/chat", tags=["AI Assistant"])

@router.post("", response_model=ChatResponse, dependencies=[Depends(rate_limit)])
def chat(payload: ChatRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try:
        return answer_chat(db, user.id, payload.message, payload.conversation_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=502, detail="The AI service could not complete this request. Please retry.")

@router.get("/conversations")
def list_conversations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Conversation).filter_by(user_id=user.id).order_by(Conversation.updated_at.desc()).all()
    return [{"id": row.id, "title": row.title, "created_at": row.created_at, "updated_at": row.updated_at} for row in rows]

@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.query(Conversation).filter_by(id=conversation_id, user_id=user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = db.query(Message).filter_by(conversation_id=row.id).order_by(Message.created_at.asc()).all()
    return {
        "id": row.id,
        "title": row.title,
        "messages": [{"id": m.id, "role": m.role, "content": m.content, "intent": m.intent, "sources": json.loads(m.sources_json or "[]"), "created_at": m.created_at} for m in messages],
    }

@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.query(Conversation).filter_by(id=conversation_id, user_id=user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(row)
    db.commit()
