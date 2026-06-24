"""
Recruiter Pipeline Router — candidates assigned to recruiter, interview scheduling,
feedback submission, and proceed/reject decisions.
"""
from datetime import datetime, timezone, date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import require_recruiter, get_current_user
from app.models.user import User
from app.models.candidate import Candidate, CandidateStatus
from app.models.application import Application, ApplicationStatus
from app.models.audit import AuditLog

router = APIRouter(prefix="/recruiter", tags=["Recruiter"])

RECRUITER_STATUSES = [
    ApplicationStatus.forwarded_to_recruiter,
    ApplicationStatus.recruiter_review,
    ApplicationStatus.interview_scheduled,
    ApplicationStatus.interview_completed,
    ApplicationStatus.recommended,
]


def _app_to_dict(app: Application) -> dict:
    c = app.candidate
    r = app.assigned_recruiter
    return {
        "application_id": app.id,
        "status": app.status,
        "forwarded_at": app.forwarded_at.isoformat() if app.forwarded_at else None,
        # Interview
        "interview_date": app.interview_date,
        "interview_time": app.interview_time,
        "interview_mode": app.interview_mode,
        "interview_link": app.interview_link,
        # Feedback
        "technical_rating": app.technical_rating,
        "communication_rating": app.communication_rating,
        "problem_solving_rating": app.problem_solving_rating,
        "overall_recommendation": app.overall_recommendation,
        "interview_notes": app.interview_notes,
        "recruiter_decision": app.recruiter_decision,
        "returned_to_hr": app.returned_to_hr,
        "current_round": app.current_round or 1,
        # Candidate
        "candidate_id": c.id,
        "name": f"{c.first_name} {c.last_name}",
        "email": c.email,
        "phone": c.phone,
        "skills": c.skills or [],
        "experience_years": c.experience_years,
        "department": c.department,
        "match_score": c.match_score,
        "ai_summary": c.ai_summary,
        "resume_text": c.resume_text,
        "location": c.location,
        "linkedin_url": c.linkedin_url,
        "github_url": c.github_url,
        "education": c.education or [],
        "work_experience": c.work_experience or [],
        # Recruiter
        "assigned_recruiter": r.full_name if r else None,
        "job_id": app.job_id,
        "recruiter_notes": app.recruiter_notes,
    }


@router.get("/pipeline")
async def recruiter_pipeline(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    """Candidates assigned specifically to this recruiter."""
    stmt = (
        select(Application)
        .join(Candidate)
        .where(
            Application.status.in_(RECRUITER_STATUSES),
            Application.assigned_recruiter_id == current_user.id,
            Application.archived == False,
        )
        .order_by(Application.forwarded_at.desc().nullsfirst())
    )
    apps = (await db.execute(stmt)).scalars().all()

    # Eager-load relationships
    result = []
    for app in apps:
        await db.refresh(app, ["candidate", "assigned_recruiter"])
        result.append(_app_to_dict(app))

    # Auto-send day-of meeting link emails for online interviews happening today
    today_str = date.today().isoformat()  # "2026-06-21"
    for app in apps:
        if (
            app.status == ApplicationStatus.interview_scheduled
            and app.interview_date == today_str
            and app.interview_mode == "online"
            and app.interview_link
            and not app.meeting_link_sent
        ):
            try:
                await db.refresh(app, ["candidate"])
                candidate = app.candidate
                from app.mcp.email_mcp import email_mcp
                await email_mcp.send_template_email(
                    template_name="meeting_link",
                    to_email=candidate.email,
                    variables={
                        "candidate_name": f"{candidate.first_name} {candidate.last_name}",
                        "interview_time": app.interview_time or "your scheduled time",
                        "meeting_link": app.interview_link,
                    },
                )
                app.meeting_link_sent = True
                db.add(app)
                await db.commit()
                print(f"[Recruiter] Day-of meeting link sent to {candidate.email}")
            except Exception as e:
                print(f"[Recruiter] Day-of email error: {e}")

    # Group by tab
    assigned = [r for r in result if r["status"] == "forwarded_to_recruiter"]
    scheduled = [r for r in result if r["status"] == "interview_scheduled"]
    feedback_pending = [r for r in result if r["status"] == "interview_completed"]
    completed = [r for r in result if r["status"] in ("recommended", "recruiter_review")]

    return {
        "assigned": assigned,
        "scheduled": scheduled,
        "feedback_pending": feedback_pending,
        "completed": completed,
        "total": len(result),
    }


class ScheduleInterviewRequest(BaseModel):
    application_id: int
    interview_date: str      # "2024-07-20"
    interview_time: str      # "10:00 AM"
    interview_mode: str      # online | offline
    interview_link: Optional[str] = None
    notes: Optional[str] = None


@router.post("/schedule-interview")
async def schedule_interview(
    data: ScheduleInterviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    app = (await db.execute(
        select(Application).where(Application.id == data.application_id)
    )).scalar_one_or_none()
    if not app:
        raise HTTPException(404, "Application not found")

    app.interview_date = data.interview_date
    app.interview_time = data.interview_time
    app.interview_mode = data.interview_mode
    app.interview_link = data.interview_link
    app.status = ApplicationStatus.interview_scheduled
    if data.notes:
        app.recruiter_notes = data.notes

    # Update candidate status
    candidate = (await db.execute(
        select(Candidate).where(Candidate.id == app.candidate_id)
    )).scalar_one_or_none()
    if candidate:
        candidate.status = CandidateStatus.interview_scheduled

    db.add(AuditLog(
        user_id=current_user.id,
        action="interview_scheduled",
        resource_type="application",
        resource_id=app.id,
        details={"date": data.interview_date, "time": data.interview_time, "mode": data.interview_mode},
    ))
    await db.commit()

    # Send interview invitation email
    if candidate:
        try:
            from app.mcp.email_mcp import email_mcp
            await email_mcp.send_template_email(
                template_name="interview_invitation",
                to_email=candidate.email,
                variables={
                    "candidate_name": f"{candidate.first_name} {candidate.last_name}",
                    "job_title": "Position at TalentFlow",
                    "interview_time": f"{data.interview_date} at {data.interview_time}",
                    "interview_format": data.interview_mode.capitalize(),
                    "meeting_link": data.interview_link or "Will be shared separately",
                    "duration": "60",
                },
            )
        except Exception as e:
            print(f"[Recruiter] Email error: {e}")

    return {"success": True, "message": f"Interview scheduled for {data.interview_date} at {data.interview_time}"}


class FeedbackRequest(BaseModel):
    application_id: int
    technical_rating: int
    communication_rating: int
    problem_solving_rating: int
    overall_recommendation: str   # strongly_recommend | recommend | neutral | reject
    interview_notes: str


@router.post("/feedback")
async def submit_feedback(
    data: FeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    app = (await db.execute(
        select(Application).where(Application.id == data.application_id)
    )).scalar_one_or_none()
    if not app:
        raise HTTPException(404, "Application not found")

    app.technical_rating = data.technical_rating
    app.communication_rating = data.communication_rating
    app.problem_solving_rating = data.problem_solving_rating
    app.overall_recommendation = data.overall_recommendation
    app.interview_notes = data.interview_notes
    app.status = ApplicationStatus.interview_completed

    db.add(AuditLog(
        user_id=current_user.id,
        action="interview_feedback_submitted",
        resource_type="application",
        resource_id=app.id,
        details={"recommendation": data.overall_recommendation},
    ))
    await db.commit()
    return {"success": True, "message": "Feedback submitted"}


class DecisionRequest(BaseModel):
    application_id: int
    decision: str   # proceed | reject
    notes: Optional[str] = None


@router.post("/decision")
async def recruiter_decision(
    data: DecisionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    if data.decision not in ("proceed", "reject"):
        raise HTTPException(400, "decision must be 'proceed' or 'reject'")

    app = (await db.execute(
        select(Application).where(Application.id == data.application_id)
    )).scalar_one_or_none()
    if not app:
        raise HTTPException(404, "Application not found")

    app.recruiter_decision = data.decision
    if data.notes:
        app.recruiter_notes = (app.recruiter_notes or "") + f"\n{data.notes}"

    candidate = (await db.execute(
        select(Candidate).where(Candidate.id == app.candidate_id)
    )).scalar_one_or_none()

    if data.decision == "proceed":
        app.status = ApplicationStatus.recommended
        app.returned_to_hr = True
        if candidate:
            candidate.status = CandidateStatus.shortlisted
    else:
        app.status = ApplicationStatus.rejected
        app.archived = True
        app.final_hr_decision = "rejected"
        if candidate:
            candidate.status = CandidateStatus.rejected

    db.add(AuditLog(
        user_id=current_user.id,
        action=f"recruiter_decision_{data.decision}",
        resource_type="application",
        resource_id=app.id,
        details={"decision": data.decision},
    ))
    await db.commit()
    return {"success": True, "decision": data.decision}


@router.get("/recruiters")
async def list_recruiters(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all recruiter users for HR to choose when forwarding."""
    from app.models.user import UserRole
    users = (await db.execute(
        select(User).where(User.role.in_(["recruiter", "admin"]), User.is_active == True)
    )).scalars().all()
    return [{"id": u.id, "name": u.full_name, "email": u.email, "role": u.role} for u in users]
