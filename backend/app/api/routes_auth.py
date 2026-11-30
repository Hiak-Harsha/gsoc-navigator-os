from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    is_admin_email,
    seed_default_skills_for_user,
    verify_password,
)
from app.database import get_db
from app.models.user import User
from app.schemas.user import TokenOut, UserLogin, UserOut, UserRegister

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    if not email_norm or "@" not in email_norm:
        raise HTTPException(status_code=400, detail="Valid email address is required.")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")

    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    now = datetime.now(timezone.utc)
    user = User(
        name=payload.name.strip() or email_norm.split("@")[0],
        email=email_norm,
        password_hash=hash_password(payload.password),
        is_admin=is_admin_email(email_norm),
        github_username=(payload.github_username or "").strip() or None,
        university=payload.university.strip(),
        education=payload.education.strip(),
        graduation_year=payload.graduation_year,
        academic_stage=payload.academic_stage.strip(),
        interests=payload.interests.strip(),
        last_login_at=now,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    seed_default_skills_for_user(db, user)
    db.refresh(user)

    token = create_access_token(user)
    return TokenOut(access_token=token, user=user)


@router.post("/login", response_model=TokenOut)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    user.is_admin = is_admin_email(user.email)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    token = create_access_token(user)
    return TokenOut(access_token=token, user=user)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
