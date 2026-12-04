from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class AuthRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

class AuthLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    display_name: str | None = None
    created_at: datetime

class ProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=100)

class PasswordUpdate(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=128)

class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    file_name: str
    vehicle_name: str
    version: int
    is_active: bool
    upload_date: datetime
    processing_status: str
    error_message: str | None = None
    page_count: int | None = None
    chunk_count: int | None = None

class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=5000)
    conversation_id: int | None = None

class SourceOut(BaseModel):
    document_id: int
    document_name: str
    vehicle_name: str
    page_number: int
    section: str | None = None
    excerpt: str

class ChatResponse(BaseModel):
    conversation_id: int
    answer: str
    intent: str
    sources: list[SourceOut]
    confidence: str
    missing_information: list[str] = Field(default_factory=list)

class ConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    intent: str | None
    sources: list[dict]
    created_at: datetime
