"""
Agents Router — exposes all 11 AI agent endpoints.
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.security import get_current_user, require_recruiter, require_hr
from app.models.user import User
from app.agents.copilot_agent import copilot_agent
from app.agents.communication_agent import communication_agent
from app.agents.intelligence_agent import intelligence_agent
from app.agents.summary_agent import summary_agent
from app.agents.categorization_agent import categorization_agent
from app.agents.screening_agent import screening_agent

router = APIRouter(prefix="/agents", tags=["AI Agents"])


class CopilotQuery(BaseModel):
    query: str
    conversation_history: list = []


class EmailRequest(BaseModel):
    candidate_id: int
    email_type: str  # shortlist, rejection, followup, custom
    job_title: Optional[str] = None
    custom_context: Optional[str] = None


class CustomEmailRequest(BaseModel):
    candidate_id: int
    subject: str
    context: str


@router.post("/copilot")
async def hr_copilot(
    data: CopilotQuery,
    current_user: User = Depends(require_recruiter),
):
    """HR Copilot — natural language query interface for recruitment intelligence."""
    if data.conversation_history:
        return await copilot_agent.chat(
            data.conversation_history + [{"role": "user", "content": data.query}],
            user_role=current_user.role,
        )
    return await copilot_agent.answer_query(data.query, user_role=current_user.role)


@router.post("/email/send")
async def send_candidate_email(
    data: EmailRequest,
    current_user: User = Depends(require_recruiter),
):
    """Send automated emails to candidates via Communication Agent."""
    if data.email_type == "shortlist":
        return await communication_agent.send_shortlist_email(data.candidate_id, data.job_title or "Position")
    elif data.email_type == "rejection":
        return await communication_agent.send_rejection_email(data.candidate_id, data.job_title or "Position")
    elif data.email_type == "custom" and data.custom_context:
        return await communication_agent.send_custom_email(
            data.candidate_id, data.job_title or "Follow Up", data.custom_context
        )
    else:
        raise HTTPException(status_code=400, detail="Invalid email_type or missing required fields")


@router.get("/intelligence/{candidate_id}")
async def get_candidate_intelligence(
    candidate_id: int,
    current_user: User = Depends(require_recruiter),
):
    """Get candidate intelligence report (reapplication analysis)."""
    return await intelligence_agent.analyze_reapplicant(candidate_id)


@router.post("/intelligence/{candidate_id}/record-outcome")
async def record_application_outcome(
    candidate_id: int,
    job_id: Optional[int] = None,
    job_title: str = "Unknown",
    outcome: str = "rejected",
    rejection_reason: Optional[str] = None,
    current_user: User = Depends(require_hr),
):
    return await intelligence_agent.record_application_outcome(
        candidate_id=candidate_id,
        job_id=job_id,
        job_title=job_title,
        outcome=outcome,
        rejection_reason=rejection_reason,
    )


@router.post("/summarize/{candidate_id}")
async def regenerate_summary(
    candidate_id: int,
    current_user: User = Depends(require_recruiter),
):
    """Regenerate AI summary for a candidate."""
    from app.mcp.candidate_mcp import candidate_mcp
    from app.core.database import get_db
    from sqlalchemy import select
    from app.models.candidate import Candidate
    from app.core.database import AsyncSessionLocal

    profile = await candidate_mcp.get_candidate_profile(candidate_id)
    if "error" in profile:
        raise HTTPException(status_code=404, detail=profile["error"])

    summary = await summary_agent.generate_summary(profile)

    if not summary.get("parse_error"):
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
            candidate = result.scalar_one_or_none()
            if candidate:
                candidate.ai_summary = summary.get("summary")
                await db.commit()

    return summary
