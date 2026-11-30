from fastapi import APIRouter, Depends
from app.auth import get_current_user
from app.models.user import User
from app.services.gsoc_intelligence import gsoc_intelligence

router = APIRouter(prefix="/gsoc", tags=["GSoC Intelligence"])

@router.get("/eligibility")
def get_eligibility(current_user: User = Depends(get_current_user)):
    profile_data = {
        "graduation_year": current_user.graduation_year,
        "university": current_user.university,
        "academic_stage": current_user.academic_stage
    }
    return gsoc_intelligence.verify_eligibility(profile_data)

@router.get("/timeline")
def get_timeline():
    return gsoc_intelligence.get_timeline_2027()

@router.get("/resources")
def get_resources():
    return gsoc_intelligence.OFFICIAL_SOURCES
