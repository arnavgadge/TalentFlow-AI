"""
HR Pipeline Router — multi-stage HR view:
new applications, forwarded candidates, received from recruiter, final decisions.
"""
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import require_hr
from app.models.user import User
from app.models.candidate import Candidate, CandidateStatus
from app.models.application import Application, ApplicationStatus
from app.models.audit import AuditLog

router = APIRouter(prefix="/hr", tags=["HR Pipeline"])

ROUND_LABELS = {1: "Round 1", 2: "Round 2", 3: "HR Round"}


def _candidate_dict(c: Candidate, app: Optional[Application] = None) -> dict:
    base = {
        "candidate_id": c.id,
        "name": f"{c.first_name} {c.last_name}",
        "email": c.email,
        "phone": c.phone,
        "skills": c.skills or [],
        "experience_years": c.experience_years,
        "department": c.department,
        "match_score": c.match_score,
        "ai_summary": c.ai_summary,
        "status": c.status,
        "source": c.source,
        "location": c.location,
        "education": c.education or [],
        "work_experience": c.work_experience or [],
        "linkedin_url": c.linkedin_url,
        "is_reapplicant": c.is_reapplicant,
        "reapplication_count": c.reapplication_count or 0,
    }
    if app:
        base.update({
            "application_id": app.id,
            "app_status": app.status,
            "forwarded_at": app.forwarded_at.isoformat() if app.forwarded_at else None,
            "returned_to_hr": app.returned_to_hr,
            "final_hr_decision": app.final_hr_decision,
            "current_round": app.current_round or 1,
            # Recruiter feedback
            "technical_rating": app.technical_rating,
            "communication_rating": app.communication_rating,
            "problem_solving_rating": app.problem_solving_rating,
            "overall_recommendation": app.overall_recommendation,
            "interview_notes": app.interview_notes,
            "recruiter_decision": app.recruiter_decision,
            "recruiter_notes": app.recruiter_notes,
            "assigned_recruiter_id": app.assigned_recruiter_id,
            "interview_date": app.interview_date,
            "interview_time": app.interview_time,
            "interview_mode": app.interview_mode,
        })
    return base


@router.get("/pipeline")
async def hr_pipeline(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_hr),
):
    """Full HR pipeline broken into 3 tabs (archived candidates move to admin view)."""

    # 1. New applications — applied/screening candidates with no active (non-archived) application
    new_apps_stmt = select(Candidate).where(
        Candidate.status.in_([CandidateStatus.applied, CandidateStatus.screening])
    ).order_by(Candidate.created_at.desc())
    new_candidates = (await db.execute(new_apps_stmt)).scalars().all()

    # Filter out candidates that already have a non-archived active application
    active_candidate_ids_stmt = select(Application.candidate_id).where(
        Application.archived == False
    )
    active_ids = set((await db.execute(active_candidate_ids_stmt)).scalars().all())
    new_candidates = [c for c in new_candidates if c.id not in active_ids]

    # 2. Forwarded — applications currently with recruiter (not archived)
    fwd_stmt = select(Application).join(Candidate).where(
        Application.status.in_([
            ApplicationStatus.forwarded_to_recruiter,
            ApplicationStatus.recruiter_review,
            ApplicationStatus.interview_scheduled,
            ApplicationStatus.interview_completed,
        ]),
        Application.archived == False,
    ).order_by(Application.forwarded_at.desc().nullsfirst())
    fwd_apps = (await db.execute(fwd_stmt)).scalars().all()

    # 3. Received back from recruiter (returned_to_hr=True, no final decision yet, not archived)
    recv_stmt = select(Application).join(Candidate).where(
        Application.returned_to_hr == True,
        Application.final_hr_decision.is_(None),
        Application.archived == False,
    ).order_by(Application.updated_at.desc().nullsfirst())
    recv_apps = (await db.execute(recv_stmt)).scalars().all()

    async def build_app_list(apps):
        result = []
        for app in apps:
            await db.refresh(app, ["candidate"])
            result.append(_candidate_dict(app.candidate, app))
        return result

    return {
        "new_applications": [_candidate_dict(c) for c in new_candidates],
        "forwarded": await build_app_list(fwd_apps),
        "received_from_recruiter": await build_app_list(recv_apps),
    }


class FinalDecisionRequest(BaseModel):
    application_id: int
    decision: str          # offer | reject
    notes: Optional[str] = None


@router.post("/final-decision")
async def hr_final_decision(
    data: FinalDecisionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_hr),
):
    if data.decision not in ("offer", "reject"):
        raise HTTPException(400, "decision must be 'offer' or 'reject'")

    app = (await db.execute(
        select(Application).where(Application.id == data.application_id)
    )).scalar_one_or_none()
    if not app:
        raise HTTPException(404, "Application not found")

    app.final_hr_decision = data.decision
    # Archive the application — moves to admin view, removed from HR/Recruiter pipeline
    app.archived = True

    candidate = (await db.execute(
        select(Candidate).where(Candidate.id == app.candidate_id)
    )).scalar_one_or_none()

    if data.decision == "offer":
        app.status = ApplicationStatus.offer_sent
        if candidate:
            candidate.status = CandidateStatus.offer_sent
        if candidate:
            try:
                from app.mcp.email_mcp import email_mcp
                body = f"""Dear {candidate.first_name},

We are delighted to extend an offer of employment for the position you applied for.

Based on your performance across {ROUND_LABELS.get(app.current_round or 1, 'all rounds')}, we believe you would be an excellent addition to our team.

{f'HR Notes: {data.notes}' if data.notes else ''}

Please respond within 5 business days to accept this offer.

We look forward to welcoming you aboard!

Best regards,
TalentFlow AI HR Team"""
                await email_mcp.send_email(
                    to_email=candidate.email,
                    subject="Job Offer — TalentFlow AI",
                    body=body,
                )
            except Exception as e:
                print(f"[HR] Offer email error: {e}")
    else:
        app.status = ApplicationStatus.rejected
        if candidate:
            candidate.status = CandidateStatus.rejected
        if candidate:
            try:
                from app.mcp.email_mcp import email_mcp
                body = f"""Dear {candidate.first_name},

Thank you for your time and interest in the position at TalentFlow AI.

After careful consideration, we have decided not to move forward with your application at this time.

{f'Feedback: {data.notes}' if data.notes else ''}

We appreciate the effort you put into the interview process and encourage you to apply again in the future.

Best regards,
TalentFlow AI HR Team"""
                await email_mcp.send_email(
                    to_email=candidate.email,
                    subject="Application Update — TalentFlow AI",
                    body=body,
                )
            except Exception as e:
                print(f"[HR] Rejection email error: {e}")

    db.add(AuditLog(
        user_id=current_user.id,
        action=f"hr_final_decision_{data.decision}",
        resource_type="application",
        resource_id=app.id,
        details={"decision": data.decision},
    ))
    await db.commit()
    return {"success": True, "decision": data.decision, "archived": True}


class AdvanceRoundRequest(BaseModel):
    application_id: int
    round: int              # 2 = Round 2 (back to recruiter), 3 = HR Round (stays with HR)
    custom_message: Optional[str] = None


@router.post("/advance-round")
async def advance_to_round(
    data: AdvanceRoundRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_hr),
):
    """HR advances a candidate to Round 2 (back to recruiter) or HR Round (final HR stage)."""
    if data.round not in (2, 3):
        raise HTTPException(400, "round must be 2 (Round 2) or 3 (HR Round)")

    app = (await db.execute(
        select(Application).where(Application.id == data.application_id)
    )).scalar_one_or_none()
    if not app:
        raise HTTPException(404, "Application not found")

    candidate = (await db.execute(
        select(Candidate).where(Candidate.id == app.candidate_id)
    )).scalar_one_or_none()

    app.current_round = data.round
    round_label = ROUND_LABELS[data.round]

    if data.round == 2:
        # Send back to recruiter for another round
        app.status = ApplicationStatus.forwarded_to_recruiter
        app.returned_to_hr = False
        app.recruiter_decision = None
        # Clear previous round's feedback for fresh submission
        app.technical_rating = None
        app.communication_rating = None
        app.problem_solving_rating = None
        app.overall_recommendation = None
        app.interview_notes = None
        app.interview_date = None
        app.interview_time = None
        app.interview_link = None
        if candidate:
            candidate.status = CandidateStatus.interview_scheduled

        email_subject = f"Great News — Advancing to {round_label}!"
        email_body = f"""Dear {candidate.first_name if candidate else 'Candidate'},

Congratulations! We are pleased to inform you that you have been selected to advance to {round_label} of our interview process.

{f'{data.custom_message}' if data.custom_message else 'Our team was impressed with your performance and looks forward to speaking with you further.'}

You will be contacted shortly to schedule your {round_label} interview.

Best regards,
TalentFlow AI HR Team"""

    else:  # round == 3 (HR Round)
        # Stays with HR — just update the round label
        app.status = ApplicationStatus.recommended

        email_subject = f"Advancing to {round_label} — TalentFlow AI"
        email_body = f"""Dear {candidate.first_name if candidate else 'Candidate'},

We are excited to inform you that you have progressed to the {round_label} of our hiring process.

{f'{data.custom_message}' if data.custom_message else 'This is the final stage where our HR team will connect with you directly.'}

We will reach out shortly to schedule your {round_label} meeting.

Best regards,
TalentFlow AI HR Team"""

    # Send email notification to candidate
    if candidate:
        try:
            from app.mcp.email_mcp import email_mcp
            await email_mcp.send_email(
                to_email=candidate.email,
                subject=email_subject,
                body=email_body,
            )
        except Exception as e:
            print(f"[HR] Advance round email error: {e}")

    db.add(AuditLog(
        user_id=current_user.id,
        action=f"hr_advance_to_{round_label.lower().replace(' ', '_')}",
        resource_type="application",
        resource_id=app.id,
        details={"round": data.round, "round_label": round_label},
    ))
    await db.commit()
    return {"success": True, "round": data.round, "round_label": round_label}


class ForwardRequest(BaseModel):
    candidate_id: int
    recruiter_id: Optional[int] = None
    job_title: Optional[str] = None
    notes: Optional[str] = None


@router.post("/forward-to-recruiter")
async def forward_to_recruiter(
    data: ForwardRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_hr),
):
    """Forward a candidate to a recruiter — creates/updates application record."""
    candidate = (await db.execute(
        select(Candidate).where(Candidate.id == data.candidate_id)
    )).scalar_one_or_none()
    if not candidate:
        raise HTTPException(404, "Candidate not found")

    # Resolve recruiter
    recruiter_id = data.recruiter_id
    recruiter = None
    if recruiter_id:
        recruiter = (await db.execute(
            select(User).where(User.id == recruiter_id)
        )).scalar_one_or_none()
    if not recruiter:
        from app.models.user import UserRole
        recruiter = (await db.execute(
            select(User).where(User.role == UserRole.recruiter, User.is_active == True)
        )).scalars().first()
    if not recruiter:
        recruiter = current_user

    existing_app = (await db.execute(
        select(Application).where(Application.candidate_id == data.candidate_id)
    )).scalars().first()

    if existing_app:
        existing_app.status = ApplicationStatus.forwarded_to_recruiter
        existing_app.assigned_recruiter_id = recruiter.id
        existing_app.forwarded_at = datetime.now(timezone.utc)
        existing_app.archived = False
        existing_app.current_round = 1
        if data.notes:
            existing_app.recruiter_notes = data.notes
        app = existing_app
    else:
        app = Application(
            candidate_id=data.candidate_id,
            job_id=None,
            status=ApplicationStatus.forwarded_to_recruiter,
            assigned_recruiter_id=recruiter.id,
            forwarded_at=datetime.now(timezone.utc),
            recruiter_notes=data.notes,
            current_round=1,
        )
        db.add(app)

    candidate.status = CandidateStatus.screening

    db.add(AuditLog(
        user_id=current_user.id,
        action="forwarded_to_recruiter",
        resource_type="candidate",
        resource_id=candidate.id,
        details={"recruiter_id": recruiter.id, "recruiter_name": recruiter.full_name},
    ))
    await db.commit()

    try:
        from app.mcp.email_mcp import email_mcp
        skills_str = ", ".join((candidate.skills or [])[:6]) or "N/A"
        await email_mcp.send_email(
            to_email=recruiter.email,
            subject=f"[TalentFlow] New Candidate Assigned — {candidate.first_name} {candidate.last_name}",
            body=f"""Hi {recruiter.full_name},

A new candidate has been assigned to you for review.

Candidate: {candidate.first_name} {candidate.last_name}
Email: {candidate.email}
Department: {candidate.department}
Experience: {candidate.experience_years} years
Skills: {skills_str}
Match Score: {f"{candidate.match_score:.0f}%" if candidate.match_score else "N/A"}

AI Summary:
{candidate.ai_summary or "No summary available."}

HR Notes: {data.notes or "None"}

Please log in to TalentFlow AI to review and schedule an interview.

Best regards,
{current_user.full_name} | TalentFlow AI""",
        )
    except Exception as e:
        print(f"[HR] Forward email error: {e}")

    return {
        "success": True,
        "assigned_to": recruiter.full_name,
        "recruiter_email": recruiter.email,
        "application_id": app.id,
    }
