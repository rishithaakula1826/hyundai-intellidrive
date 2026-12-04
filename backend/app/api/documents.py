from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException, BackgroundTasks, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import Document, User
from app.schemas.schemas import DocumentOut
from app.core.security import get_current_user
from app.core.config import settings
from app.rag.pdf_processor import process_document_task
from app.rag.vector_store import delete_document_vectors
from app.core.rate_limit import rate_limit

router = APIRouter(prefix="/api/documents", tags=["Documents"])
PDF_MAGIC = b"%PDF-"

@router.post("/upload", response_model=DocumentOut, status_code=202)
def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    vehicle_name: str | None = Form(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _limit: None = Depends(rate_limit),
):
    original_name = Path(file.filename or "brochure.pdf").name[:255]
    if Path(original_name).suffix.lower() != ".pdf":
        raise HTTPException(status_code=415, detail="Only PDF brochures are supported")
    if file.content_type not in {"application/pdf", "application/octet-stream", "application/x-pdf"}:
        raise HTTPException(status_code=415, detail="The uploaded file must be a PDF")
    data = file.file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Maximum PDF size is {settings.max_upload_mb} MB")
    if not data.startswith(PDF_MAGIC):
        raise HTTPException(status_code=415, detail="The file does not have a valid PDF signature")
    stored_name = f"{uuid4().hex}.pdf"
    destination = settings.upload_path / stored_name
    destination.write_bytes(data)
    requested_vehicle = (vehicle_name or "").strip()[:100] or "Unidentified"
    max_version = db.query(Document.version).filter(
        Document.user_id == user.id,
        Document.vehicle_name == requested_vehicle,
    ).order_by(Document.version.desc()).first()
    version = (max_version[0] + 1) if max_version else 1
    record = Document(
        user_id=user.id,
        file_name=original_name,
        stored_name=stored_name,
        vehicle_name=requested_vehicle,
        version=version,
        file_path=str(destination),
        processing_status="uploaded",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    background_tasks.add_task(process_document_task, record.id)
    return record

@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Document).filter(Document.user_id == user.id).order_by(Document.upload_date.desc()).all()

@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = db.query(Document).filter_by(id=document_id, user_id=user.id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found")
    return record

@router.get("/{document_id}/file")
def view_document(document_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = db.query(Document).filter_by(id=document_id, user_id=user.id).first()
    if not record or not Path(record.file_path).is_file():
        raise HTTPException(status_code=404, detail="Document file not found")
    return FileResponse(record.file_path, media_type="application/pdf", filename=record.file_name, content_disposition_type="inline")

@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = db.query(Document).filter_by(id=document_id, user_id=user.id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        delete_document_vectors(record.id)
    except Exception:
        # Keep deletion moving; orphan-vector cleanup can be retried by maintenance tooling.
        pass
    path = Path(record.file_path)
    db.delete(record)
    db.commit()
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass
