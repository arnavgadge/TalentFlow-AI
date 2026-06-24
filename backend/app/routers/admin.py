"""
Admin Router — view all finalized (archived) candidates split into Accepted / Rejected.
Also provides reapplicant history lookup.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import require_admin
from app.models.user import User
from app.models.candidate import Candidate
from app.models.application import Application

router = APIRouter(prefix="/admin", tags=["Admin"])


def _finalized_dict(app: Application) -> dict:
    c = app.candidate
    return {
        "application_id": app.id,
        "candidate_id": c.id,
        "name": f"{c.first_name} {c.last_name}",
        "email": c.email,
        "phone": c.phone,
        "skills": c.skills or [],
        "experience_years": c.experience_years,
        "department": c.department,
        "match_score": c.match_score,
        "ai_summary": c.ai_summary,
        "is_reapplicant": c.is_reapplicant,
        "reapplication_count": c.reapplication_count or 0,
        "location": c.location,
        "linkedin_url": c.linkedin_url,
        "education": c.education or [],
        "work_experience": c.work_experience or [],
        # Interview details
        "interview_date": app.interview_date,
        "interview_time": app.interview_time,
        "interview_mode": app.interview_mode,
        "current_round": app.current_round or 1,
        # Recruiter feedback
        "technical_rating": app.technical_rating,
        "communication_rating": app.communication_rating,
        "problem_solving_rating": app.problem_solving_rating,
        "overall_recommendation": app.overall_recommendation,
        "interview_notes": app.interview_notes,
        "recruiter_decision": app.recruiter_decision,
        "recruiter_notes": app.recruiter_notes,
        # Final outcome
        "final_hr_decision": app.final_hr_decision,
        "applied_at": app.applied_at.isoformat() if app.applied_at else None,
        "updated_at": app.updated_at.isoformat() if app.updated_at else None,
    }


@router.get("/pipeline")
async def admin_pipeline(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """All finalized candidates split into Accepted and Rejected sections."""
    stmt = (
        select(Application)
        .join(Candidate)
        .where(Application.archived == True)
        .order_by(Application.updated_at.desc().nullsfirst())
    )
    apps = (await db.execute(stmt)).scalars().all()

    accepted = []
    rejected = []
    for app in apps:
        await db.refresh(app, ["candidate"])
        entry = _finalized_dict(app)
        if app.final_hr_decision == "offer":
            accepted.append(entry)
        else:
            rejected.append(entry)

    return {
        "accepted": accepted,
        "rejected": rejected,
        "total_accepted": len(accepted),
        "total_rejected": len(rejected),
    }
