import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.core.config import settings
from app.database.session import Base, engine
from app.models import User, Document, Conversation, Message  # noqa: F401
from app.api import auth, documents, chat, vehicles, dashboard

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("hyundai-intellidrive")

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Document-grounded Hyundai automotive consultation API",
    docs_url="/docs",
    redoc_url="/redoc",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token", "Authorization"],
)

@app.on_event("startup")
def startup():
    if settings.environment.lower() == "production":
        if settings.jwt_secret_key.startswith("change-this-") or len(settings.jwt_secret_key) < 32:
            raise RuntimeError("Set a strong JWT_SECRET_KEY before starting in production")
        if not settings.cookie_secure:
            raise RuntimeError("COOKIE_SECURE must be true in production")
    Base.metadata.create_all(bind=engine)
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    logger.info("Hyundai IntelliDrive API started")

@app.get("/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected", "service": settings.app_name}
    except Exception:
        return JSONResponse(status_code=503, content={"status": "degraded", "database": "unavailable"})

app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(vehicles.router)
app.include_router(dashboard.router)
