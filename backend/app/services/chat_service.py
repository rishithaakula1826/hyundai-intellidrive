import json
import re
from sqlalchemy.orm import Session
from app.agents.intents import classify_intent, extract_vehicle_names
from app.models.models import Conversation, Message
from app.rag.retriever import retrieve_sources
from app.services.llm_service import generate_answer
from app.core.config import settings

def answer_chat(db: Session, user_id: int, message: str, conversation_id: int | None) -> dict:
    if conversation_id:
        conversation = db.query(Conversation).filter_by(id=conversation_id, user_id=user_id).first()
        if not conversation:
            raise ValueError("Conversation not found")
    else:
        title = message.strip().replace("\n", " ")[:72] or "New conversation"
        conversation = Conversation(user_id=user_id, title=title)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    history_rows = db.query(Message).filter_by(conversation_id=conversation.id).order_by(Message.created_at.desc()).limit(8).all()
    history = [{"role": "user", "content": row.content} for row in reversed(history_rows) if row.role == "user"]
    intent = classify_intent(message)
    vehicles = extract_vehicle_names(message)
    # For follow-up questions, carry vehicle entities forward from recent user turns.
    if not vehicles:
        for old in reversed(history):
            if old["role"] == "user":
                vehicles = extract_vehicle_names(old["content"])
                if vehicles:
                    break
    sources = retrieve_sources(db, user_id, message, vehicles)
    usable = [source for source in sources if source["score"] >= settings.minimum_retrieval_score]
    # Keep a cautious fallback when scores are low; only the LLM sees actual excerpts and
    # the system prompt requires it to abstain when they do not support an answer.
    answer = generate_answer(message, usable, history)
    allowed_ids = {f"S{i}" for i in range(1, len(usable) + 1)}
    answer = re.sub(r"\[(S\d+)\]", lambda match: match.group(0) if match.group(1) in allowed_ids else "[invalid source reference removed]", answer)
    source_list = [{k: s[k] for k in ["document_id", "document_name", "vehicle_name", "page_number", "section", "excerpt"]} for s in usable]
    db.add(Message(conversation_id=conversation.id, role="user", content=message, intent=intent))
    db.add(Message(conversation_id=conversation.id, role="assistant", content=answer, intent=intent, sources_json=json.dumps(source_list)))
    db.commit()
    db.refresh(conversation)
    return {
        "conversation_id": conversation.id,
        "answer": answer,
        "intent": intent,
        "sources": source_list,
        "confidence": "supported" if usable else "insufficient_context",
        "missing_information": [] if usable else ["No sufficiently relevant indexed brochure content was retrieved."],
    }
