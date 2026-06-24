from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from app.core.database import get_db
from app.core.security import get_current_user, require_recruiter, require_hr
from app.models.interview import Interview, InterviewStatus, InterviewType
from app.models.user import User
from app.agents.scheduling_agent import scheduling_agent
from app.agents.assignment_agent import assignment_agent
from app.agents.readiness_agent import readiness_agent
from app.agents.communication_agent import communication_agent
from app.services.audit_service import log_action

router = APIRouter(prefix="/interviews", tags=["Interviews"])


class ScheduleInterviewRequest(BaseModel):
    candidate_id: int
    job_id: int
    application_id: Optional[int] = None
    interview_type: InterviewType = InterviewType.technical
    preferred_date: Optional[datetime] = None
    duration_minutes: int = 60
    auto_assign_interviewer: bool = True
    interviewer_id: Optional[int] = None


class InterviewFeedback(BaseModel):
    feedback: str
    rating: int  # 1-5
    outcome: str  # pass, fail, hold


@router.get("")
async def list_interviews(
    status: Optional[str] = Query(None),
    candidate_id: Optional[int] = Query(None),
    interviewer_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Interview)
    if status:
        stmt = stmt.where(Interview.status == status)
    if candidate_id:
        stmt = stmt.where(Interview.candidate_id == candidate_id)
    if interviewer_id:
        stmt = stmt.where(Interview.interviewer_id == interviewer_id)

    # Interviewers only see their own interviews
    if current_user.role in ("backend_interviewer", "frontend_interviewer"):
        stmt = stmt.where(Interview.interviewer_id == current_user.id)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar()
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(stmt)
    interviews = result.scalars().all()

    return {
        "total": total,
        "interviews": [
            {
                "id": i.id,
                "candidate_id": i.candidate_id,
                "interviewer_id": i.interviewer_id,
                "job_id": i.job_id,
                "interview_type": i.interview_type,
                "status": i.status,
                "scheduled_at": i.scheduled_at.isoformat() if i.scheduled_at else None,
                "duration_minutes": i.duration_minutes,
                "meeting_link": i.meeting_link,
                "feedback": i.feedback,
                "rating": i.rating,
                "outcome": i.outcome,
            }
            for i in interviews
        ],
    }


@router.post("/schedule", status_code=201)
async def schedule_interview(
    data: ScheduleInterviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    from app.mcp.candidate_mcp import candidate_mcp
    from app.models.job import Job

    profile = await candidate_mcp.get_candidate_profile(data.candidate_id)
    if "error" in profile:
        raise HTTPException(status_code=404, detail=profile["error"])

    # Auto-assign interviewer if requested
    interviewer_id = data.interviewer_id
    assignment_result = None
    if data.auto_assign_interviewer and not interviewer_id:
        assignment_result = await assignment_agent.assign_interviewer(profile)
        interviewer_id = assignment_result.get("assigned_interviewer_id")
        if not interviewer_id:
            raise HTTPException(status_code=500, detail="Could not find a suitable interviewer")

    # Schedule via Scheduling Agent
    schedule_result = await scheduling_agent.schedule_interview(
        candidate_id=data.candidate_id,
        interviewer_id=interviewer_id,
        job_id=data.job_id,
        application_id=data.application_id,
        interview_type=data.interview_type,
        preferred_date=data.preferred_date,
        duration_minutes=data.duration_minutes,
    )

    if "error" in schedule_result:
        raise HTTPException(status_code=500, detail=schedule_result["error"])

    # Fetch job for email
    job_result = await db.execute(select(Job).where(Job.id == data.job_id))
    job = job_result.scalar_one_or_none()
    job_title = job.title if job else "Position"

    # Send interview invitation email
    await communication_agent.send_interview_invitation(
        candidate_id=data.candidate_id,
        job_title=job_title,
        interview_time=schedule_result.get("scheduled_at", ""),
        interview_format=data.interview_type,
        meeting_link=schedule_result.get("meeting_link", "TBD"),
        duration=data.duration_minutes,
    )

    await log_action(
        db, "interview_scheduled",
        user_id=current_user.id,
        resource_type="interview",
        resource_id=schedule_result.get("interview_id"),
        details={"candidate_id": data.candidate_id, "job_id": data.job_id},
    )

    return {
        **schedule_result,
        "assignment": assignment_result,
        "email_sent": True,
    }


@router.get("/{interview_id}/brief")
async def get_preparation_brief(
    interview_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Interview).where(Interview.id == interview_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    from app.models.job import Job
    job_result = await db.execute(select(Job).where(Job.id == interview.job_id))
    job = job_result.scalar_one_or_none()

    brief = await readiness_agent.generate_preparation_brief(
        candidate_id=interview.candidate_id,
        job_title=job.title if job else "Unknown Position",
        job_description=job.description if job else "",
        interview_type=str(interview.interview_type),
    )

    # Cache brief in DB
    if not brief.get("parse_error"):
        interview.preparation_brief = brief.get("candidate_summary", "")
        interview.suggested_questions = [q.get("question", "") for q in brief.get("suggested_questions", [])]
        await db.commit()

    await log_action(db, "interview_brief_viewed", user_id=current_user.id, resource_type="interview", resource_id=interview_id)
    return brief


@router.post("/{interview_id}/feedback")
async def submit_feedback(
    interview_id: int,
    data: InterviewFeedback,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Interview).where(Interview.id == interview_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    interview.feedback = data.feedback
    interview.rating = data.rating
    interview.outcome = data.outcome
    interview.status = InterviewStatus.completed

    await log_action(db, "interview_feedback_submitted", user_id=current_user.id, resource_type="interview", resource_id=interview_id)
    return {"success": True, "interview_id": interview_id}
