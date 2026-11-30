from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import json
from app.database import get_db
from app.models.organization import Organization, Repository
from app.schemas.organization import OrganizationOut, OrgComparisonRequest
from app.services.org_matcher import org_matcher
from app.services.portfolio_seed import ensure_cern_org_seeded
from app.auth import get_current_user
from app.models.organization import Organization, Repository, UserOrganizationPreference
from app.models.user import User

router = APIRouter(prefix="/organizations", tags=["Organizations"])

def seed_organizations_if_empty(db: Session, user: User):
    for raw_org_data in org_matcher.CURATED_ORGS:
        org_data = dict(raw_org_data)
        repos_data = org_data.pop("repositories", [])
        slug = org_data["slug"]
        existing = db.query(Organization).filter(Organization.slug == slug).first()
        if not existing:
            org = Organization(**org_data)
            db.add(org)
            db.commit()
            db.refresh(org)
            for repo_data in repos_data:
                repo = Repository(organization_id=org.id, **repo_data)
                db.add(repo)
            db.commit()
    ensure_cern_org_seeded(db)

    # Compute & persist per-user personalized fit scores without mutating global orgs
    all_orgs = db.query(Organization).all()
    for org in all_orgs:
        org_dict = {
            "name": org.name,
            "slug": org.slug,
            "description": org.description or "",
            "primary_languages": org.primary_languages or "[]",
            "topics": org.topics or "[]",
            "past_participation_years": org.past_participation_years or "[]",
            "contribution_guide_url": org.contribution_guide_url,
            "community_channel": org.community_channel,
        }
        fit = org_matcher.calculate_fit_score(org_dict, user)
        pref = (
            db.query(UserOrganizationPreference)
            .filter(UserOrganizationPreference.user_id == user.id, UserOrganizationPreference.organization_id == org.id)
            .first()
        )
        if not pref:
            pref = UserOrganizationPreference(
                user_id=user.id,
                organization_id=org.id,
                fit_score=fit["fit_score"],
                confidence_level=fit["confidence_level"],
                fit_reasons=json.dumps(fit["fit_reasons"]),
                skill_gaps=json.dumps(fit["skill_gaps"]),
                suggested_strategy=fit["suggested_strategy"],
                is_shortlisted=False,
            )
            db.add(pref)
        else:
            pref.fit_score = fit["fit_score"]
            pref.confidence_level = fit["confidence_level"]
            pref.fit_reasons = json.dumps(fit["fit_reasons"])
            pref.skill_gaps = json.dumps(fit["skill_gaps"])
            pref.suggested_strategy = fit["suggested_strategy"]
    db.commit()


@router.get("", response_model=List[OrganizationOut])
def list_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    seed_organizations_if_empty(db, current_user)
    orgs = db.query(Organization).all()
    prefs = {
        p.organization_id: p
        for p in db.query(UserOrganizationPreference).filter(UserOrganizationPreference.user_id == current_user.id).all()
    }
    # Auto-shortlist top 2 best-fit orgs for a brand new user if they haven't shortlisted any yet
    if prefs and not any(p.is_shortlisted for p in prefs.values()):
        top_prefs = sorted(prefs.values(), key=lambda p: p.fit_score, reverse=True)[:2]
        for tp in top_prefs:
            tp.is_shortlisted = True
        db.commit()

    personalized = []
    for org in orgs:
        pref = prefs.get(org.id)
        out = OrganizationOut.model_validate(org)
        if pref:
            out.fit_score = pref.fit_score
            out.confidence_level = pref.confidence_level
            out.fit_reasons = pref.fit_reasons
            out.skill_gaps = pref.skill_gaps
            out.suggested_strategy = pref.suggested_strategy
            out.is_shortlisted = pref.is_shortlisted
        personalized.append(out)

    personalized.sort(key=lambda o: o.fit_score, reverse=True)

    # Filter to genuinely tailored organizations when user has completed onboarding
    if getattr(current_user, "onboarding_completed", False):
        tailored = [o for o in personalized if o.is_shortlisted or o.fit_score >= 42.0]
        if len(tailored) < 4:
            tailored = personalized[:5]
        return tailored[:8]

    return personalized


@router.post("/{org_id}/shortlist")
def toggle_shortlist(
    org_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    pref = (
        db.query(UserOrganizationPreference)
        .filter(UserOrganizationPreference.user_id == current_user.id, UserOrganizationPreference.organization_id == org_id)
        .first()
    )
    if not pref:
        seed_organizations_if_empty(db, current_user)
        pref = (
            db.query(UserOrganizationPreference)
            .filter(UserOrganizationPreference.user_id == current_user.id, UserOrganizationPreference.organization_id == org_id)
            .first()
        )
    pref.is_shortlisted = not pref.is_shortlisted
    db.commit()
    return {"id": org.id, "is_shortlisted": pref.is_shortlisted}

@router.post("/compare")
def compare_organizations(payload: OrgComparisonRequest, db: Session = Depends(get_db)):
    orgs = db.query(Organization).filter(Organization.id.in_(payload.org_ids)).all()
    results = []
    for org in orgs:
        results.append({
            "id": org.id,
            "name": org.name,
            "fit_score": org.fit_score,
            "is_confirmed_2027": org.is_confirmed_2027,
            "languages": json.loads(org.primary_languages or "[]"),
            "topics": json.loads(org.topics or "[]"),
            "skill_gaps": json.loads(org.skill_gaps or "[]"),
            "community_channel": org.community_channel,
            "guidelines_url": org.contribution_guide_url
        })
    return results
