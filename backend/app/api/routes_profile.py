from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models.user import User, Skill
from app.schemas.user import UserUpdate, UserOut, SkillCreate, SkillOut

router = APIRouter(prefix="/profile", tags=["Profile & Skills"])


@router.get("", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("", response_model=UserOut)
def update_profile(
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updates = data.model_dump(exclude_unset=True)
    # Never allow privilege escalation via profile update
    updates.pop("is_admin", None)
    for field, val in updates.items():
        if field == "github_username" and isinstance(val, str):
            val = val.strip() or None
        if field == "github_token" and isinstance(val, str):
            val = val.strip() or None
        setattr(current_user, field, val)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/skills", response_model=SkillOut)
def add_or_update_skill(
    skill_in: SkillCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = (
        db.query(Skill)
        .filter(Skill.user_id == current_user.id, Skill.name == skill_in.name)
        .first()
    )
    if existing:
        for field, val in skill_in.model_dump(exclude_unset=True).items():
            setattr(existing, field, val)
        db.commit()
        db.refresh(existing)
        return existing
    new_skill = Skill(user_id=current_user.id, **skill_in.model_dump())
    db.add(new_skill)
    db.commit()
    db.refresh(new_skill)
    return new_skill
