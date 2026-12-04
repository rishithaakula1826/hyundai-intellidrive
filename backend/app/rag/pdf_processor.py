import re
from pathlib import Path
import fitz
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LCDocument
from app.rag.vector_store import add_chunks, delete_document_vectors
from app.database.session import SessionLocal
from app.models.models import Document

VEHICLES = ["Alcazar", "Creta", "i20", "Aura", "Venue", "Verna", "Exter", "Tucson", "Grand i10 Nios", "Ioniq 5", "Kona"]
VARIANT_TERMS = ["E", "EX", "S", "S(O)", "SX", "SX(O)", "Executive", "Prestige", "Platinum", "Signature", "Corporate", "Knight", "Sportz", "Asta", "Magna", "Era", "N Line", "N8", "N10"]

def identify_vehicle(text: str, filename: str) -> str:
    haystack = f"{filename} {text[:12000]}".lower()
    matches = [name for name in VEHICLES if name.lower() in haystack]
    if not matches:
        return "Unidentified"
    # Longest match first avoids Grand i10 Nios being reduced to i10-like partials.
    return sorted(matches, key=len, reverse=True)[0]

def canonicalize_vehicle(value: str, text: str, filename: str) -> str:
    if value and value != "Unidentified":
        for model in VEHICLES:
            if model.lower() in value.lower():
                return model
        return value.strip()[:100]
    return identify_vehicle(text, filename)

def identify_variant(text: str) -> str:
    upper = text.upper()
    found = [term for term in VARIANT_TERMS if re.search(rf"(?<![A-Z0-9]){re.escape(term.upper())}(?![A-Z0-9])", upper)]
    return ", ".join(dict.fromkeys(found[:4])) if found else "Unspecified"

def extract_pdf_pages(file_path: str) -> tuple[list[dict], int]:
    pages = []
    with fitz.open(file_path) as pdf:
        for index, page in enumerate(pdf):
            text = page.get_text("text", sort=True) or ""
            # Preserve brochure specification tables when PyMuPDF can detect them.
            try:
                tables = page.find_tables()
                for table_index, table in enumerate(tables.tables):
                    rows = table.extract() or []
                    rendered = [" | ".join(str(cell or "").strip() for cell in row) for row in rows]
                    if rendered:
                        text += f"\n[TABLE {table_index + 1}]\n" + "\n".join(rendered)
            except Exception:
                pass
            text = re.sub(r"[ \t]+", " ", text)
            text = re.sub(r"\n{3,}", "\n\n", text).strip()
            if text:
                pages.append({"page_number": index + 1, "text": text})
        page_count = len(pdf)
    return pages, page_count

def process_document_task(document_id: int) -> None:
    db = SessionLocal()
    try:
        record = db.get(Document, document_id)
        if not record:
            return
        record.processing_status = "processing"
        record.error_message = None
        db.commit()
        pages, page_count = extract_pdf_pages(record.file_path)
        if not pages:
            raise ValueError("No selectable text was found. This brochure may be scanned; OCR is not enabled in this build.")
        combined = "\n".join(page["text"] for page in pages)
        vehicle = canonicalize_vehicle(record.vehicle_name, combined, record.file_name)
        splitter = RecursiveCharacterTextSplitter(chunk_size=1100, chunk_overlap=180, add_start_index=True, separators=["\n\n", "\n", ". ", " ", ""])
        chunks: list[LCDocument] = []
        ids: list[str] = []
        for page in pages:
            page_variant = identify_variant(page["text"])
            page_chunks = splitter.split_text(page["text"])
            for chunk_index, chunk_text in enumerate(page_chunks):
                variant = identify_variant(chunk_text) or page_variant
                if variant == "Unspecified":
                    variant = page_variant
                chunk_id = f"doc-{record.id}-p-{page['page_number']}-c-{chunk_index}"
                chunks.append(LCDocument(page_content=chunk_text, metadata={
                    "document_id": str(record.id),
                    "user_id": str(record.user_id),
                    "vehicle_name": vehicle,
                    "variant_name": variant,
                    "page_number": int(page["page_number"]),
                    "file_name": record.file_name,
                    "chunk_id": chunk_id,
                    "section": "",
                    "is_active": "true",
                }))
                ids.append(chunk_id)
        if not chunks:
            raise ValueError("The PDF did not contain enough readable text to index.")
        # Idempotent reprocessing: remove any partial vectors from an earlier attempt.
        delete_document_vectors(record.id)
        add_chunks(chunks, ids)
        record.vehicle_name = vehicle
        if vehicle != "Unidentified":
            previous = db.query(Document).filter(
                Document.user_id == record.user_id,
                Document.vehicle_name == vehicle,
                Document.is_active.is_(True),
                Document.id != record.id,
            ).all()
            highest_version = max([record.version, *[item.version + 1 for item in previous]])
            record.version = highest_version
            for old_record in previous:
                old_record.is_active = False
        record.page_count = page_count
        record.chunk_count = len(chunks)
        record.processing_status = "processed"
        record.error_message = None
        db.commit()
        # Old versions remain available for audit/download, but are deactivated and
        # removed from vector search to prevent mixing current and superseded specs.
        for old_record in (previous if vehicle != "Unidentified" else []):
            try:
                delete_document_vectors(old_record.id)
            except Exception:
                pass
    except Exception as exc:
        db.rollback()
        record = db.get(Document, document_id)
        if record:
            record.processing_status = "failed"
            record.error_message = str(exc)[:1000]
            db.commit()
    finally:
        db.close()
