import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models.monitoring import Task
from app.models.organization import UserOrganizationPreference
from app.models.user import User, Skill
from app.schemas.user import OnboardingSubmit, UserUpdate, UserOut, SkillCreate, SkillOut
from app.services.pr_monitor import pr_monitor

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
    updates.pop("is_admin", None)
    prev_gh = current_user.github_username
    for field, val in updates.items():
        if field == "github_username" and isinstance(val, str):
            val = val.strip() or None
        if field == "github_token" and isinstance(val, str):
            val = val.strip() or None
        setattr(current_user, field, val)
    db.commit()
    db.refresh(current_user)

    if current_user.github_username and current_user.github_username != prev_gh:
        try:
            pr_monitor.sync_user_github_prs(db, current_user)
            db.refresh(current_user)
        except Exception:
            pass
    return current_user


@router.post("/onboarding", response_model=UserOut)
def complete_onboarding(
    payload: OnboardingSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    current_user.preferred_languages = json.dumps([l.strip() for l in payload.preferred_languages if l.strip()])
    current_user.target_domains = json.dumps([d.strip() for d in payload.target_domains if d.strip()])
    current_user.gsoc_goal = payload.gsoc_goal.strip()
    current_user.weekly_hours = max(1, min(60, payload.weekly_hours))
    current_user.experience_level = payload.experience_level.strip()
    if payload.github_username is not None:
        current_user.github_username = payload.github_username.strip() or None
    if payload.interests:
        current_user.interests = payload.interests.strip()
    current_user.onboarding_completed = True

    # Ensure selected languages exist in user's skill profile
    existing_skills = {s.name.lower() for s in current_user.skills}
    for lang in payload.preferred_languages:
        clean = lang.strip()
        if clean and clean.lower() not in existing_skills:
            db.add(
                Skill(
                    user_id=current_user.id,
                    name=clean,
                    category="programming",
                    estimated_level=3 if payload.experience_level.lower() == "advanced" else 2,
                    practical_experience="Selected during personalized onboarding",
                )
            )
            existing_skills.add(clean.lower())

    # Seed personalized starter tasks if user has none
    if db.query(Task).filter(Task.user_id == current_user.id).count() == 0:
        domains_str = ", ".join(payload.target_domains[:2]) or "open-source"
        langs_str = ", ".join(payload.preferred_languages[:2]) or "your stack"
        db.add_all([
            Task(
                user_id=current_user.id,
                title=f"Explore top {domains_str} organizations matching {langs_str}",
                description="Review your personalized Organization Discovery rankings and shortlist 2–3 target orgs.",
                priority="high",
                reason=f"Tailored to your goal: {payload.gsoc_goal}",
                estimated_hours=1.0,
                status="pending",
                completion_criteria="At least 2 organizations shortlisted in your workspace.",
            ),
            Task(
                user_id=current_user.id,
                title="Pick a Level 1 / Start Now issue and launch Contribution Mentor",
                description="Use the 8-Step Contribution Mentor to reproduce and understand a starter issue.",
                priority="critical",
                reason="First merged PR is the strongest GSoC acceptance signal.",
                estimated_hours=2.5,
                status="pending",
                completion_criteria="Issue reproduced locally with root cause documented.",
            ),
        ])

    db.commit()
    db.refresh(current_user)

    # Recompute personalized organization rankings & shortlists for this user
    db.query(UserOrganizationPreference).filter(UserOrganizationPreference.user_id == current_user.id).delete()
    db.commit()
    from app.api.routes_orgs import seed_organizations_if_empty
    seed_organizations_if_empty(db, current_user)

    if current_user.github_username:
        try:
            pr_monitor.sync_user_github_prs(db, current_user)
            db.refresh(current_user)
        except Exception:
            pass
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
