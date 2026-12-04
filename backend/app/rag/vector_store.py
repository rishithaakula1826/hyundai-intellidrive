import chromadb
from functools import lru_cache
from langchain_chroma import Chroma
from langchain_core.documents import Document as LCDocument
from app.core.config import settings
from app.rag.embeddings import get_embeddings

@lru_cache(maxsize=1)
def get_chroma_client():
    return chromadb.PersistentClient(path=str(settings.chroma_path))

@lru_cache(maxsize=1)
def get_vector_store() -> Chroma:
    return Chroma(
        client=get_chroma_client(),
        collection_name=settings.chroma_collection,
        embedding_function=get_embeddings(),
        collection_metadata={"hnsw:space": "cosine"},
    )

def add_chunks(chunks: list[LCDocument], ids: list[str]) -> None:
    if chunks:
        get_vector_store().add_documents(chunks, ids=ids)

def delete_document_vectors(document_id: int) -> None:
    # Use the shared Chroma client to avoid loading the embedding model for deletion.
    collection = get_chroma_client().get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )
    collection.delete(where={"document_id": str(document_id)})
