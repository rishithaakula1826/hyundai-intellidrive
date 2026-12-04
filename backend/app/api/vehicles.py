from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import User
from app.core.security import get_current_user
from app.services.chat_service import answer_chat
from app.core.rate_limit import rate_limit

router = APIRouter(prefix="/api/vehicles", tags=["Vehicle Consultation"])

class CompareRequest(BaseModel):
    vehicle_one: str = Field(min_length=1, max_length=100)
    vehicle_two: str = Field(min_length=1, max_length=100)
    categories: list[str] = Field(default_factory=lambda: ["Engine", "Transmission", "Safety", "Comfort", "Technology", "Performance", "Seating"])

class RecommendRequest(BaseModel):
    requirements: str = Field(min_length=10, max_length=3000)
    candidate_vehicles: list[str] = Field(default_factory=list, max_length=8)

@router.post("/compare")
def compare(payload: CompareRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user), _limit: None = Depends(rate_limit)):
    categories = ", ".join(payload.categories[:12])
    prompt = (f"Compare Hyundai {payload.vehicle_one} and Hyundai {payload.vehicle_two} using only their uploaded brochures. "
              f"Create a side-by-side table covering: {categories}. Include source citations for each supported cell. "
              "Explicitly mark any unavailable category as not stated in the uploaded brochure.")
    return answer_chat(db, user.id, prompt, None)

@router.post("/recommend")
def recommend(payload: RecommendRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user), _limit: None = Depends(rate_limit)):
    candidates = ", ".join(payload.candidate_vehicles) if payload.candidate_vehicles else "all available Hyundai models in my uploaded brochures"
    prompt = (f"Recommend a Hyundai vehicle for this customer: {payload.requirements}. Candidate vehicles: {candidates}. "
              "Compare the requirements against retrieved brochure evidence, explain trade-offs, and clearly state what data is missing.")
    return answer_chat(db, user.id, prompt, None)
