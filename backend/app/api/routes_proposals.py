from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import json
from app.auth import get_current_user
from app.database import get_db
from app.models.proposal import Proposal
from app.models.organization import Organization
from app.models.user import User
from app.schemas.proposal import ProposalOut, ProposalCreate, ProposalUpdate, ProposalAuditResult
from app.services.proposal_service import proposal_service

router = APIRouter(prefix="/proposals", tags=["Proposal Studio"])

@router.get("", response_model=List[ProposalOut])
def list_proposals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if db.query(Proposal).filter(Proposal.user_id == current_user.id).count() == 0:
        org = db.query(Organization).first()
        org_id = org.id if org else 1
        sample_milestones = [
            {"week": 1, "milestone": "Community Bonding & Dev Setup", "deliverables": "Run full test suite locally, agree on API signatures with mentors.", "tests": "Validate local build."},
            {"week": 2, "milestone": "Core Architecture & Module Setup", "deliverables": "Implement core module interfaces and edge-case validation.", "tests": "Add unit tests for boundary inputs."},
            {"week": 3, "milestone": "Primary Feature Implementation", "deliverables": "Build main deliverable and integrate with upstream APIs.", "tests": "Regression tests across affected modules."},
            {"week": 4, "milestone": "Midterm Checkpoint & Docs", "deliverables": "Complete docstring coverage and user documentation.", "tests": "Run doctests and integration suite."},
            {"week": 5, "milestone": "Buffer Week & Mentor Feedback", "deliverables": "Address mentor review notes and edge-case hardening.", "tests": "Full benchmark & CI suite."},
            {"week": 6, "milestone": "Final Polish & Submission", "deliverables": "Merge final PRs, clean git history, submit final evaluation.", "tests": "CI/CD full green validation."}
        ]
        p = Proposal(
            user_id=current_user.id,
            organization_id=org_id,
            title="GSoC 2027 Starter Proposal Template",
            project_idea_title="Starter Project Idea (Customize for Your Target Org)",
            status="draft",
            abstract="Outline your project goals, impact on the organization, and deliverables.",
            problem_statement="Describe the current limitation or bug in the codebase and why solving it matters.",
            proposed_solution="Detail your technical approach, API design, and module changes.",
            architecture_overview="List the files and subsystems you will modify.",
            weekly_milestones=json.dumps(sample_milestones),
            deliverables=json.dumps(["Core implementation", "Unit & regression tests", "Documentation & examples"]),
            testing_strategy="Pytest / unit test suite with parameterized fixtures and CI validation.",
            risks_and_mitigation="Designated Week 5 as a dedicated buffer week to handle mentor review cycles without falling behind.",
            prior_contributions=json.dumps([])
        )
        db.add(p)
        db.commit()

    return db.query(Proposal).filter(Proposal.user_id == current_user.id).all()

@router.get("/{proposal_id}", response_model=ProposalOut)
def get_proposal(
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.user_id == current_user.id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return proposal

@router.post("", response_model=ProposalOut)
def create_proposal(
    data: ProposalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proposal = Proposal(user_id=current_user.id, **data.model_dump())
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    return proposal

@router.put("/{proposal_id}", response_model=ProposalOut)
def update_proposal(
    proposal_id: int,
    data: ProposalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.user_id == current_user.id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    for field, val in data.model_dump(exclude_unset=True).items():
        setattr(proposal, field, val)
    db.commit()
    db.refresh(proposal)
    return proposal

@router.post("/{proposal_id}/audit", response_model=ProposalAuditResult)
def audit_proposal(
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.user_id == current_user.id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    audit_res = proposal_service.audit_proposal(proposal)
    db.commit()
    return audit_res
