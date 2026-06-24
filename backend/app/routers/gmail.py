"""
Gmail Router — inbox display, accept/dismiss, outbound email.
"""
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from app.core.security import get_current_user, require_hr, require_recruiter
from app.models.user import User
from app.services.gmail_inbox import (
    fetch_inbox, accept_email, dismiss_email, check_gmail_status,
)
from app.agents.communication_agent import communication_agent
from app.core.database import AsyncSessionLocal
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/gmail", tags=["Gmail"])


# ── Status ─────────────────────────────────────────────────────────────────────

@router.get("/status")
async def gmail_status(current_user: User = Depends(get_current_user)):
    return await check_gmail_status()


# ── Inbox (manual HR review) ───────────────────────────────────────────────────

@router.get("/inbox")
async def get_inbox(current_user: User = Depends(require_hr)):
    """Return last 20 inbox emails (excluding dismissed) for HR to review."""
    return await fetch_inbox()


class AcceptRequest(BaseModel):
    message_id: str


@router.post("/inbox/accept")
async def accept_inbox_email(
    data: AcceptRequest,
    current_user: User = Depends(require_hr),
):
    """HR accepts an email — extract candidate details and create candidate."""
    result = await accept_email(data.message_id, current_user.id)
    if "error" in result and result["error"] != "duplicate":
        return JSONResponse(status_code=400, content=result)
    return result


class DismissRequest(BaseModel):
    message_id: str


@router.post("/inbox/dismiss")
async def dismiss_inbox_email(
    data: DismissRequest,
    current_user: User = Depends(require_hr),
):
    """HR dismisses an email — it will not appear in the inbox view again."""
    return await dismiss_email(data.message_id, current_user.id)


# ── Legacy poll-inbox (kept for dashboard button compatibility) ────────────────

@router.post("/poll-inbox")
async def poll_inbox(current_user: User = Depends(require_hr)):
    """Redirect to fetch_inbox for dashboard compatibility."""
    data = await fetch_inbox()
    return {
        "processed": 0,
        "skipped": 0,
        "new_candidates": [],
        "message": f"Found {data.get('total', 0)} email(s) — visit Gmail Inbox to review them.",
        "inbox_count": data.get("total", 0),
    }


# ── Outbound email ─────────────────────────────────────────────────────────────

class ForwardToRecruiterRequest(BaseModel):
    candidate_id: int
    job_title: Optional[str] = None
    notes: Optional[str] = None


@router.post("/forward-to-recruiter")
async def forward_to_recruiter(
    data: ForwardToRecruiterRequest,
    current_user: User = Depends(require_hr),
):
    from app.mcp.candidate_mcp import candidate_mcp
    from app.mcp.email_mcp import email_mcp

    profile = await candidate_mcp.get_candidate_profile(data.candidate_id)
    if "error" in profile:
        return profile

    name      = profile.get("name", "Unknown")
    skills    = ", ".join(profile.get("skills", [])[:6]) or "N/A"
    exp       = profile.get("experience_years", 0)
    score     = profile.get("match_score")
    score_str = f"{score:.0f}%" if score else "Not scored"
    summary   = profile.get("ai_summary") or "No summary available."
    job_title = data.job_title or "Open Position"
    notes     = data.notes or "Please review and proceed."

    subject = f"[TalentFlow] New Candidate for Review — {name} | {job_title}"
    body = f"""Hi Recruiter,

A new candidate has been assigned to you for review.

─────────────────────────────────────────
Name         : {name}
Email        : {profile.get("email", "")}
Department   : {profile.get("department", "Unknown")}
Experience   : {exp} years
Match Score  : {score_str}
Position     : {job_title}

SKILLS
{skills}

AI SUMMARY
{summary}

HR NOTES
{notes}
─────────────────────────────────────────

Please log in to TalentFlow AI to take action.

Best regards,
{current_user.full_name}"""

    result = await email_mcp.send_email(
        to_email="recruiter@talentflow.ai", subject=subject, body=body
    )

    from app.models.candidate import Candidate, CandidateStatus
    async with AsyncSessionLocal() as db:
        c = (await db.execute(
            select(Candidate).where(Candidate.id == data.candidate_id)
        )).scalar_one_or_none()
        if c and c.status == CandidateStatus.applied:
            c.status = CandidateStatus.screening
            await db.commit()

    return {**result, "forwarded_to": "recruiter@talentflow.ai", "candidate": name}


class SendEmailRequest(BaseModel):
    candidate_id: int
    email_type: str
    job_title: Optional[str] = None
    interview_time: Optional[str] = None
    interview_format: Optional[str] = None
    meeting_link: Optional[str] = None
    duration: Optional[int] = 60
    custom_subject: Optional[str] = None
    custom_context: Optional[str] = None


@router.post("/send")
async def send_email(
    data: SendEmailRequest,
    current_user: User = Depends(require_recruiter),
):
    if data.email_type == "shortlist":
        return await communication_agent.send_shortlist_email(data.candidate_id, data.job_title or "Position")
    elif data.email_type == "rejection":
        return await communication_agent.send_rejection_email(data.candidate_id, data.job_title or "Position")
    elif data.email_type == "interview_invitation":
        return await communication_agent.send_interview_invitation(
            candidate_id=data.candidate_id,
            job_title=data.job_title or "Position",
            interview_time=data.interview_time or "TBD",
            interview_format=data.interview_format or "Video Call",
            meeting_link=data.meeting_link or "Link will be shared",
            duration=data.duration or 60,
        )
    elif data.email_type == "offer":
        return await communication_agent.send_custom_email(
            candidate_id=data.candidate_id,
            subject=f"Job Offer — {data.job_title or 'Position'}",
            context=f"We are pleased to extend a job offer for the {data.job_title or 'Position'} role.",
        )
    elif data.email_type == "custom":
        return await communication_agent.send_custom_email(
            candidate_id=data.candidate_id,
            subject=data.custom_subject or "Update on your application",
            context=data.custom_context or "",
        )
    return {"error": f"Unknown email_type: {data.email_type}"}
