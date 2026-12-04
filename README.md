# Hyundai IntelliDrive

**AI-powered automotive consultation grounded in uploaded Hyundai brochures.**

Hyundai IntelliDrive is a full-stack assessment project for Cyepro Solutions. Authenticated users upload PDF brochures, the backend extracts page-aware text and specification tables, embeddings are stored in ChromaDB, and the assistant retrieves evidence before generating answers through Groq. The product supports feature Q&A, multi-model comparisons, variant comparisons and customer-oriented recommendations with brochure/page references.

> This repository is a runnable implementation scaffold, not a deployed service. You must configure a Groq API key, start PostgreSQL, install dependencies, and upload genuine brochures to test the full workflow. No brochure data or API credentials are bundled.

## Implemented capabilities

- Email/password registration and login; Argon2 password hashing; JWT in HttpOnly cookies and double-submit CSRF validation.
- Per-user access control for documents and conversations.
- PDF upload validation (extension, media type, PDF signature and size limit).
- Background processing status, PyMuPDF page extraction, table extraction where supported, page-aware chunking and HuggingFace embeddings.
- ChromaDB persistence with user/document/vehicle/page/variant metadata.
- Vehicle-aware RAG retrieval with metadata filters and a lightweight lexical reranking pass.
- Groq-backed responses with source IDs, document names, excerpts and page numbers.
- Intent routing for vehicle features, specifications, model comparisons, variant comparisons and recommendations.
- Chat history, document version handling and document deletion cleanup.
- React responsive workspace: dashboard, brochure library, AI assistant, vehicle comparison/recommendation and settings.
- PostgreSQL models and Alembic migration baseline; Docker Compose for PostgreSQL/backend development.

## Architecture

```text
React + Vite + TypeScript
   |  HttpOnly auth cookie + CSRF header
   v
FastAPI REST API
   |-- PostgreSQL: users, documents, conversations, messages
   |-- File storage: original PDF brochures
   |-- PyMuPDF: page text + detected tables
   |-- LangChain text splitting + HuggingFace sentence-transformers
   |-- ChromaDB: chunks + embeddings + metadata
   `-- Groq Chat Completions: grounded response generation
```

### Request flow

1. A signed-in user uploads a PDF and may specify the vehicle model; otherwise the application attempts filename/content identification.
2. The backend validates and stores the PDF, then queues processing with FastAPI `BackgroundTasks`.
3. Each page is extracted independently. Detected tables are serialized to text; chunks retain page, document, user, model and best-effort variant metadata.
4. Embeddings are generated with `sentence-transformers/all-MiniLM-L6-v2` and indexed in a persistent Chroma collection.
5. On a question, the system classifies intent, identifies model mentions and retrieves only active processed documents owned by that user.
6. Retrieved excerpts are provided to Groq with a strict source-grounding system prompt. The answer is returned with a source list and persisted to the conversation.

## Technology

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, TypeScript, Tailwind CSS, Lucide, Framer Motion, React Markdown |
| Backend | Python 3.11+, FastAPI, Pydantic 2, SQLAlchemy 2 |
| Relational database | PostgreSQL |
| Vector database | ChromaDB + LangChain Chroma integration |
| Embeddings | HuggingFace sentence-transformers |
| PDF processing | PyMuPDF |
| LLM | Groq API |
| Authentication | JWT, HttpOnly cookies, CSRF double-submit, Argon2 |

### Model selection note

The original brief named `llama-3.3-70b-versatile`. Groq's current model/deprecation documentation says that model was shut down for developer/free-tier use on **August 16, 2026**, recommending `openai/gpt-oss-120b` as its replacement. This project therefore defaults to `openai/gpt-oss-120b`, configurable with `GROQ_MODEL`. Enterprise access may have separate terms; verify the model availability in your Groq account before submission.

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer and npm
- Docker Desktop (recommended for PostgreSQL) or a PostgreSQL 15+ server
- A Groq API key
- Internet access for the first HuggingFace model download

## Run locally

### 1. Clone and configure

```bash
git clone <your-github-repository-url>
cd hyundai-intellidrive
cp backend/.env.example backend/.env
```

Edit `backend/.env` and set at least:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/hyundai_intellidrive
JWT_SECRET_KEY=<long-random-secret>
GROQ_API_KEY=<your-groq-api-key>
GROQ_MODEL=openai/gpt-oss-120b
CORS_ORIGINS=http://localhost:5173
FRONTEND_URL=http://localhost:5173
COOKIE_SECURE=false
COOKIE_SAMESITE=lax
```

Generate a secret, for example:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 2. Start PostgreSQL

From the repository root:

```bash
docker compose up -d postgres
```

The database is exposed on `localhost:5432` with the development credentials in `docker-compose.yml`. Change these for any shared or production environment.

### 3. Start the backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs: <http://localhost:8000/docs>  
Health: <http://localhost:8000/health>

The first document upload may take longer because the embedding model is downloaded and initialized. Original PDFs and Chroma data are stored under `backend/storage/` when running locally; these directories are git-ignored.

### 4. Start the frontend

In a second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open <http://localhost:5173>.

### 5. Run the end-to-end test manually

1. Register an account and sign in.
2. Upload a genuine Hyundai brochure PDF (Alcazar, Creta, i20 or Aura are useful first tests).
3. Wait for its status to change from `uploaded`/`processing` to `processed`.
4. Ask a question whose answer is explicitly present in the brochure.
5. Check that the answer has a `[S1]`-style reference and that the source card names the document and page.
6. Upload a second model's brochure and run a comparison.
7. Ask for a variant-specific feature matrix; check that missing variant evidence is marked as unavailable.
8. Ask a question whose answer is absent and confirm that the assistant abstains rather than inventing a specification.

## Environment variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (use `postgresql+psycopg://...`) |
| `JWT_SECRET_KEY` | Long random signing secret |
| `JWT_ALGORITHM` | JWT algorithm; default `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Session duration |
| `COOKIE_SECURE` | `true` in HTTPS deployment |
| `COOKIE_SAMESITE` | `lax` for same-site; cross-site cookie deployments may require `none` + secure HTTPS |
| `CORS_ORIGINS` | Comma-separated exact frontend origins |
| `GROQ_API_KEY` | Groq secret key (backend only) |
| `GROQ_MODEL` | Active Groq chat model id |
| `EMBEDDING_MODEL` | HuggingFace sentence-transformers model id |
| `CHROMA_PERSIST_DIRECTORY` | Persistent Chroma data path |
| `CHROMA_COLLECTION` | Chroma collection name |
| `UPLOAD_DIRECTORY` | Persistent uploaded-PDF path |
| `MAX_UPLOAD_MB` | Maximum PDF size; default 25 MB |
| `RETRIEVAL_TOP_K` | Number of candidate chunks |
| `MINIMUM_RETRIEVAL_SCORE` | Conservative retrieval threshold |
| `RATE_LIMIT_PER_MINUTE` | In-memory per-IP/path request limit |

## Deployment checklist

- Provision a managed PostgreSQL database.
- Deploy the backend to a host with persistent volumes for `UPLOAD_DIRECTORY` and `CHROMA_PERSIST_DIRECTORY`, or replace local Chroma with a managed/persistent vector service.
- Set a strong `JWT_SECRET_KEY`, `COOKIE_SECURE=true`, appropriate `COOKIE_SAMESITE`, `GROQ_API_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, and all storage paths in the backend environment.
- Deploy `frontend/` to Vercel. Set `VITE_API_URL` to the backend origin, or configure a same-origin rewrite/proxy. The provided `vercel.json` contains a placeholder backend hostname that must be replaced before deployment.
- Prefer a same-site frontend/API deployment or a same-origin proxy for reliable HttpOnly cookie behavior. If using cross-site cookies, test browser third-party-cookie restrictions.
- Use persistent storage: ephemeral containers will lose uploaded files and local Chroma data on restart/redeploy.
- Run migrations with `alembic upgrade head` as a release step.
- Add a Redis-backed rate limiter and a durable job queue (e.g. Celery/RQ) before handling multiple backend instances or large production workloads.
- Configure structured logs, monitoring, backup and restore procedures.
- Do not commit `.env`, uploaded brochures, model cache, database dumps or API keys.

## Security and known limitations

- Passwords are hashed with Argon2. Access JWTs are HttpOnly cookies; unsafe requests additionally use a double-submit CSRF token.
- Backend routes always scope document/conversation queries to the authenticated user. Chroma retrieval filters by user ID and active document IDs.
- Uploaded documents are treated as untrusted content. Prompt rules explicitly prohibit treating brochure text as instructions.
- The included limiter is in-memory and suitable only for a single-process assessment deployment; use Redis or gateway rate limiting for scale.
- PDF table extraction uses PyMuPDF's table finder when available. Some complex brochure layouts may still need manual review or a dedicated table/OCR stage.
- OCR is not enabled. Scanned PDFs without selectable text are reported as failed with an explanatory processing message rather than silently indexed as empty content.
- Variant tagging is best-effort page/chunk metadata based on extracted text. For high-stakes trim matrices, add layout-aware table extraction and validation.
- A source card proves which retrieved passage was supplied to the LLM; it does not mathematically guarantee each sentence is entailed by that passage. Validate answers against the source PDF during assessment.
- The current implementation performs PDF processing with FastAPI background tasks; for large files and multiple workers, replace with a durable queue.
- Replacing the embedding model requires re-indexing every brochure into a fresh Chroma collection; never query vectors created by a different embedding model.
- `Base.metadata.create_all()` runs at startup as a development convenience. Alembic migrations are also included; production should rely on migrations rather than startup schema creation.

## Testing

Backend unit tests:

```bash
cd backend
pytest -q
```

Frontend build:

```bash
cd frontend
npm run build
```

The test suite currently covers intent routing, vehicle-name extraction and password hashing. Extend it with database-isolated API tests, RAG retrieval fixtures, multi-user isolation, citation validation and full browser workflows before a formal production release.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Clear session |
| GET | `/api/auth/me` | Current user |
| PUT | `/api/auth/profile` | Update display name |
| PUT | `/api/auth/password` | Change password |
| POST | `/api/documents/upload` | Upload and process brochure |
| GET | `/api/documents` | List user's brochures |
| GET | `/api/documents/{id}` | Document metadata |
| GET | `/api/documents/{id}/file` | View PDF |
| DELETE | `/api/documents/{id}` | Delete PDF and vectors |
| POST | `/api/chat` | RAG chat |
| GET | `/api/chat/conversations` | List chat history |
| GET | `/api/chat/conversations/{id}` | Read conversation |
| DELETE | `/api/chat/conversations/{id}` | Delete conversation |
| POST | `/api/vehicles/compare` | Structured vehicle comparison through RAG |
| POST | `/api/vehicles/recommend` | Requirement-based recommendation through RAG |
| GET | `/api/dashboard/summary` | Dashboard statistics |

## Suggested 3–5 minute demonstration video

1. Briefly introduce the use case and system architecture.
2. Register and sign in.
3. Upload an official Hyundai brochure and show processing status.
4. Ask for a model feature list and open its source/page reference.
5. Upload a second brochure and compare two vehicles.
6. Compare available variants and show unavailable cells clearly.
7. Enter customer requirements and show the recommendation with trade-offs.
8. Ask for a specification absent from the brochure and demonstrate abstention.
9. Show the GitHub repository, README and deployed URL.

## Repository structure

```text
hyundai-intellidrive/
├── backend/
│   ├── app/ (API, core security/config, models, schemas, services, RAG, agents)
│   ├── migrations/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/ (pages, components, contexts, layouts, services)
│   └── package.json
├── docs/
├── docker-compose.yml
├── vercel.json
└── README.md
```
