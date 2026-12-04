import re
from collections import Counter
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.models import Document as DBDocument
from app.rag.vector_store import get_vector_store

STOPWORDS = {"the", "a", "an", "is", "are", "of", "for", "and", "or", "to", "in", "on", "with", "what", "which", "how", "does", "do", "between", "compare", "please", "tell", "me", "about"}

def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 1 and t not in STOPWORDS}

def retrieve_sources(db: Session, user_id: int, query: str, vehicle_names: list[str] | None = None, k: int | None = None) -> list[dict]:
    active_docs = db.query(DBDocument).filter(
        DBDocument.user_id == user_id,
        DBDocument.is_active.is_(True),
        DBDocument.processing_status == "processed",
    ).all()
    if not active_docs:
        return []
    doc_ids = [str(doc.id) for doc in active_docs]
    store = get_vector_store()
    filters = {"$and": [{"user_id": str(user_id)}, {"document_id": {"$in": doc_ids}}]}
    if vehicle_names:
        # Vehicle-aware retrieval first. Fall back to all of this user's active brochures
        # if naming or metadata variants differ, rather than returning an empty result.
        exact = {"$and": filters["$and"] + [{"vehicle_name": {"$in": vehicle_names}}]}
        try:
            docs_scores = store.similarity_search_with_relevance_scores(query, k=k or settings.retrieval_top_k, filter=exact)
        except Exception:
            docs_scores = []
        if len(docs_scores) < min(3, len(vehicle_names) * 2):
            docs_scores = store.similarity_search_with_relevance_scores(query, k=(k or settings.retrieval_top_k) * 2, filter=filters)
    else:
        docs_scores = store.similarity_search_with_relevance_scores(query, k=k or settings.retrieval_top_k, filter=filters)
    doc_map = {doc.id: doc for doc in active_docs}
    query_tokens = _tokens(query)
    ranked = []
    for item, semantic_score in docs_scores:
        meta = item.metadata or {}
        doc_id = int(meta.get("document_id", -1))
        db_doc = doc_map.get(doc_id)
        if not db_doc:
            continue
        chunk_tokens = _tokens(item.page_content)
        lexical = len(query_tokens & chunk_tokens) / max(1, len(query_tokens))
        combined = 0.78 * float(semantic_score) + 0.22 * lexical
        ranked.append((combined, item, db_doc))
    ranked.sort(key=lambda row: row[0], reverse=True)
    results = []
    for score, item, db_doc in ranked[:(k or settings.retrieval_top_k)]:
        results.append({
            "score": round(score, 4),
            "document_id": db_doc.id,
            "document_name": db_doc.file_name,
            "vehicle_name": db_doc.vehicle_name,
            "page_number": int(item.metadata.get("page_number", 0)),
            "section": item.metadata.get("section") or None,
            "variant_name": item.metadata.get("variant_name", "Unspecified"),
            "excerpt": item.page_content[:1600],
        })
    # Keep the best-supported chunks for each side of a comparison where possible.
    if vehicle_names and len(vehicle_names) > 1:
        balanced = []
        used = set()
        for vehicle in vehicle_names:
            for row in results:
                if row["vehicle_name"].lower() == vehicle.lower() and row["document_id"] not in used:
                    balanced.append(row)
                    used.add(row["document_id"])
                    break
        for row in results:
            if row not in balanced:
                balanced.append(row)
        results = balanced[:(k or settings.retrieval_top_k)]
    return results
