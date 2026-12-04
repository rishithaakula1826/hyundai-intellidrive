from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import User
from app.schemas.schemas import AuthRegister, AuthLogin, UserOut, PasswordUpdate, ProfileUpdate
from app.core.security import hash_password, verify_password, create_access_token, set_auth_cookies, get_current_user, require_csrf
from app.core.rate_limit import rate_limit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut, status_code=201, dependencies=[Depends(rate_limit)])
def register(payload: AuthRegister, response: Response, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    set_auth_cookies(response, create_access_token(user.id))
    return user

@router.post("/login", response_model=UserOut, dependencies=[Depends(rate_limit)])
def login(payload: AuthLogin, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    set_auth_cookies(response, create_access_token(user.id))
    return user

@router.post("/logout", status_code=204)
def logout(request: Request, response: Response):
    require_csrf(request)
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("csrf_token", path="/")
    return response

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user

@router.put("/profile", response_model=UserOut)
def update_profile(payload: ProfileUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    user.display_name = payload.display_name
    db.commit()
    db.refresh(user)
    return user

@router.put("/password", status_code=204)
def update_password(payload: PasswordUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
