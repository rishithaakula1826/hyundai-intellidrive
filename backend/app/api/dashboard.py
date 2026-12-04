from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import User, Document, Conversation
from app.core.security import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    docs = db.query(Document).filter_by(user_id=user.id).all()
    active = [d for d in docs if d.is_active]
    processed = [d for d in active if d.processing_status == "processed"]
    models = sorted({d.vehicle_name for d in processed if d.vehicle_name != "Unidentified"})
    conversations = db.query(Conversation).filter_by(user_id=user.id).order_by(Conversation.updated_at.desc()).limit(5).all()
    return {
        "total_documents": len(active),
        "processed_documents": len(processed),
        "available_models": models,
        "recent_conversations": [{"id": c.id, "title": c.title, "updated_at": c.updated_at} for c in conversations],
    }
