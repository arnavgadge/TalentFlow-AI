from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.candidate import Candidate, CandidateStatus, Department
from app.models.job import Job, JobStatus
from app.models.interview import Interview, InterviewStatus
from app.models.audit import AuditLog
from app.models.user import User
from datetime import datetime, timedelta, timezone

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats")
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Total candidates
    total_candidates = (await db.execute(select(func.count(Candidate.id)))).scalar()

    # By status
    status_counts = {}
    for status in CandidateStatus:
        count = (await db.execute(
            select(func.count(Candidate.id)).where(Candidate.status == status)
        )).scalar()
        status_counts[status.value] = count

    # By department
    dept_counts = {}
    for dept in Department:
        count = (await db.execute(
            select(func.count(Candidate.id)).where(Candidate.department == dept)
        )).scalar()
        if count > 0:
            dept_counts[dept.value] = count

    # Active jobs
    total_jobs = (await db.execute(
        select(func.count(Job.id)).where(Job.status == JobStatus.open)
    )).scalar()

    # Interviews scheduled
    upcoming_interviews = (await db.execute(
        select(func.count(Interview.id)).where(
            Interview.status == InterviewStatus.scheduled,
            Interview.scheduled_at >= datetime.now(timezone.utc),
        )
    )).scalar()

    # Reapplicants
    reapplicants = (await db.execute(
        select(func.count(Candidate.id)).where(Candidate.is_reapplicant == True)
    )).scalar()

    # Average match score
    avg_score = (await db.execute(
        select(func.avg(Candidate.match_score)).where(Candidate.match_score.isnot(None))
    )).scalar()

    return {
        "total_candidates": total_candidates,
        "total_active_jobs": total_jobs,
        "upcoming_interviews": upcoming_interviews,
        "reapplicants": reapplicants,
        "average_match_score": round(avg_score or 0, 1),
        "by_status": status_counts,
        "by_department": dept_counts,
        "hiring_funnel": {
            "applied": status_counts.get("applied", 0),
            "screening": status_counts.get("screening", 0),
            "shortlisted": status_counts.get("shortlisted", 0),
            "interview_scheduled": status_counts.get("interview_scheduled", 0),
            "interviewed": status_counts.get("interviewed", 0),
            "offer_sent": status_counts.get("offer_sent", 0),
            "hired": status_counts.get("hired", 0),
            "rejected": status_counts.get("rejected", 0),
        },
    }


@router.get("/pipeline")
async def get_pipeline(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Kanban-style candidate pipeline data."""
    pipeline = {}
    for status in CandidateStatus:
        result = await db.execute(
            select(Candidate)
            .where(Candidate.status == status)
            .limit(10)
        )
        candidates = result.scalars().all()
        pipeline[status.value] = [
            {
                "id": c.id,
                "name": f"{c.first_name} {c.last_name}",
                "email": c.email,
                "department": c.department,
                "match_score": c.match_score,
                "ai_summary": c.ai_summary,
                "is_reapplicant": c.is_reapplicant,
            }
            for c in candidates
        ]
    return pipeline


@router.get("/interviews/upcoming")
async def get_upcoming_interviews(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(Interview)
        .where(
            Interview.scheduled_at >= datetime.now(timezone.utc),
            Interview.status.in_([InterviewStatus.scheduled, InterviewStatus.confirmed]),
        )
        .order_by(Interview.scheduled_at)
        .limit(10)
    )

    if current_user.role in ("backend_interviewer", "frontend_interviewer"):
        stmt = stmt.where(Interview.interviewer_id == current_user.id)

    result = await db.execute(stmt)
    interviews = result.scalars().all()

    interview_list = []
    for i in interviews:
        # Get candidate name
        cand_result = await db.execute(select(Candidate).where(Candidate.id == i.candidate_id))
        cand = cand_result.scalar_one_or_none()
        cand_name = f"{cand.first_name} {cand.last_name}" if cand else "Unknown"

        # Get job title
        from app.models.job import Job
        job_result = await db.execute(select(Job).where(Job.id == i.job_id))
        job = job_result.scalar_one_or_none()

        interview_list.append({
            "id": i.id,
            "candidate_name": cand_name,
            "job_title": job.title if job else "Unknown",
            "interview_type": i.interview_type,
            "scheduled_at": i.scheduled_at.isoformat() if i.scheduled_at else None,
            "duration_minutes": i.duration_minutes,
            "meeting_link": i.meeting_link,
            "status": i.status,
        })

    return {"interviews": interview_list}


@router.get("/audit-logs")
async def get_audit_logs(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in ("admin", "hr"):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")

    result = await db.execute(
        select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit)
    )
    logs = result.scalars().all()
    return {
        "logs": [
            {
                "id": l.id,
                "user_id": l.user_id,
                "action": l.action,
                "resource_type": l.resource_type,
                "resource_id": l.resource_id,
                "details": l.details,
                "timestamp": l.timestamp.isoformat() if l.timestamp else None,
            }
            for l in logs
        ]
    }
