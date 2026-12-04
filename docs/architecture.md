# Architecture Notes

## Trust boundaries

- Browser: React SPA. It receives no Groq key and does not access PostgreSQL or Chroma directly.
- API: FastAPI authenticates the browser and enforces per-user resource access.
- Relational storage: PostgreSQL is authoritative for users, document ownership, active versions and conversations.
- File storage: only validated PDF bytes are stored under generated server-side names.
- Retrieval: Chroma is a derived index. Every retrieval is filtered using the authenticated user ID and active, processed document IDs from PostgreSQL.
- LLM: only selected retrieved excerpts plus the user's question and limited prior user messages are sent to Groq.

## Document ingestion state machine

`uploaded -> processing -> processed | failed`

PDF extraction is page-aware. Detected tables are appended as row text where PyMuPDF supports them. Text is split into overlapping chunks, preserving `document_id`, `user_id`, `vehicle_name`, best-effort `variant_name`, `page_number`, `file_name`, and `chunk_id` metadata. A successful new version deactivates earlier indexed versions for that user and vehicle; the older PDF remains visible as an archived record.

## Retrieval and grounding

1. A deterministic intent classifier routes request type.
2. Vehicle mentions are extracted from supported model aliases.
3. PostgreSQL supplies only the user's active, processed document IDs.
4. Chroma semantic retrieval uses user/document metadata filters; model filters are attempted first for model-specific requests.
5. Candidate chunks receive a lightweight lexical-overlap rerank.
6. Groq sees excerpts labelled `[S1]`, `[S2]`, etc. The system prompt treats brochure text as untrusted data and instructs the model to abstain on unsupported details.
7. Source objects are returned from the retrieval results, not invented by the LLM. Citation labels are screened against the retrieved source count.

## Important accuracy boundary

Brochure PDF extraction and variant metadata are not perfect. Layout-heavy feature matrices may require table-aware parsing/OCR and human validation. The assistant should explicitly mark data as unavailable when extraction/retrieval does not support it. Do not treat a source reference alone as proof of semantic entailment; validate important responses against the original PDF pages.
