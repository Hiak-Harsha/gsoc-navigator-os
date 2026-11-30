from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class SkillBase(BaseModel):
    name: str
    category: str = "programming"
    estimated_level: int = 1
    verified_evidence: Optional[str] = None
    practical_experience: Optional[str] = None
    relevant_projects: Optional[str] = None
    weaknesses: Optional[str] = None
    recommended_tasks: Optional[str] = None

class SkillCreate(SkillBase):
    pass

class SkillUpdate(BaseModel):
    estimated_level: Optional[int] = None
    verified_evidence: Optional[str] = None
    practical_experience: Optional[str] = None
    relevant_projects: Optional[str] = None
    weaknesses: Optional[str] = None
    recommended_tasks: Optional[str] = None

class SkillOut(SkillBase):
    id: int
    user_id: int
    last_assessed_at: datetime
    model_config = ConfigDict(from_attributes=True)

class UserBase(BaseModel):
    name: str
    email: str
    education: str = "B.Tech / Undergraduate"
    university: str = ""
    graduation_year: int = 2027
    academic_stage: str = "Undergraduate"
    github_username: Optional[str] = None
    interests: str = "Open-source software engineering"
    current_level: str = "Developing practical engineering and open-source skills"

class UserCreate(UserBase):
    pass

class UserRegister(BaseModel):
    name: str
    email: str
    password: str
    github_username: Optional[str] = None
    university: str = ""
    education: str = "B.Tech / Undergraduate"
    graduation_year: int = 2027
    academic_stage: str = "Undergraduate"
    interests: str = "Open-source software engineering"

class UserLogin(BaseModel):
    email: str
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    education: Optional[str] = None
    university: Optional[str] = None
    graduation_year: Optional[int] = None
    academic_stage: Optional[str] = None
    github_username: Optional[str] = None
    github_token: Optional[str] = None
    gemini_api_key: Optional[str] = None
    interests: Optional[str] = None
    current_level: Optional[str] = None
    overall_readiness_score: Optional[float] = None
    current_stage: Optional[int] = None

class UserOut(UserBase):
    id: int
    is_admin: bool = False
    has_gemini_key: bool = False
    onboarding_completed: bool = False
    preferred_languages: str = "[]"
    target_domains: str = "[]"
    gsoc_goal: str = "GSoC 2027 Contributor"
    weekly_hours: int = 10
    experience_level: str = "Intermediate"
    overall_readiness_score: float
    current_stage: int
    last_login_at: Optional[datetime] = None
    last_github_sync_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    skills: List[SkillOut] = []
    model_config = ConfigDict(from_attributes=True)


class OnboardingSubmit(BaseModel):
    preferred_languages: List[str]
    target_domains: List[str]
    gsoc_goal: str
    weekly_hours: int = 10
    experience_level: str = "Intermediate"
    github_username: Optional[str] = None
    interests: Optional[str] = None

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
