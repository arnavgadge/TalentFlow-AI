import os
import uuid
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel, EmailStr
from app.core.database import get_db
from app.core.security import get_current_user, require_recruiter, require_hr
from app.core.config import settings
from app.models.candidate import Candidate, CandidateStatus, Department
from app.models.user import User
from app.mcp.resume_mcp import resume_mcp
from app.agents.resume_agent import resume_agent
from app.agents.screening_agent import screening_agent
from app.agents.categorization_agent import categorization_agent
from app.agents.summary_agent import summary_agent
from app.agents.intelligence_agent import intelligence_agent
from app.agents.security_agent import security_agent
from app.services.audit_service import log_action

router = APIRouter(prefix="/candidates", tags=["Candidates"])


class CandidateCreate(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None


class StatusUpdate(BaseModel):
    status: CandidateStatus
    notes: Optional[str] = None


@router.get("")
async def list_candidates(
    department: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Security check
    perm = security_agent.check_permission(current_user.role, "can_view_by_department", department)
    if not perm["allowed"]:
        raise HTTPException(status_code=403, detail=perm["reason"])

    stmt = select(Candidate)
    filters = []

    # Restrict by department for interviewers
    if current_user.role in ("backend_interviewer", "frontend_interviewer"):
        perms = security_agent.get_role_permissions(current_user.role)
        allowed_depts = perms.get("allowed_departments", [])
        if allowed_depts != "__all__":
            filters.append(Candidate.department.in_(allowed_depts))

    if department:
        filters.append(Candidate.department == department)
    if status:
        filters.append(Candidate.status == status)
    if search:
        like = f"%{search}%"
        filters.append(
            (Candidate.first_name.ilike(like))
            | (Candidate.last_name.ilike(like))
            | (Candidate.email.ilike(like))
        )

    if filters:
        stmt = stmt.where(and_(*filters))

    total_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(total_stmt)).scalar()

    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(stmt)
    candidates = result.scalars().all()

    await log_action(db, "candidates_list", user_id=current_user.id, details={"filters": {"department": department, "status": status}})

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "candidates": [
            {
                "id": c.id,
                "name": f"{c.first_name} {c.last_name}",
                "email": c.email,
                "phone": c.phone,
                "department": c.department,
                "status": c.status,
                "skills": c.skills or [],
                "experience_years": c.experience_years,
                "match_score": c.match_score,
                "ai_summary": c.ai_summary,
                "is_reapplicant": c.is_reapplicant,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in candidates
        ],
    }


@router.post("/upload", status_code=201)
async def upload_resume(
    file: UploadFile = File(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    email: str = Form(...),
    phone: Optional[str] = Form(None),
    location: Optional[str] = Form(None),
    job_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    # Validate file type
    allowed_types = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Only PDF, DOCX, and TXT files are allowed")

    # Check file size
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit")

    # Check for existing candidate or create new
    result = await db.execute(select(Candidate).where(Candidate.email == email))
    candidate = result.scalar_one_or_none()
    is_reapplicant = False

    if not candidate:
        candidate = Candidate(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            location=location,
        )
        db.add(candidate)
        await db.flush()
    else:
        is_reapplicant = True
        candidate.is_reapplicant = True
        candidate.reapplication_count = (candidate.reapplication_count or 0) + 1

    # Save file
    ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
    with open(file_path, "wb") as f:
        f.write(content)

    # Store resume in Resume MCP
    resume_result = await resume_mcp.store_resume(
        candidate_id=candidate.id,
        filename=file.filename,
        file_path=file_path,
        file_type=file.content_type,
        file_size_bytes=len(content),
    )
    resume_id = resume_result.get("resume_id")

    # Run Resume Agent
    raw_text = resume_mcp.extract_text(file_path, file.content_type)
    parsed = await resume_agent.parse_resume(raw_text)

    if not parsed.get("parse_error"):
        candidate.skills = parsed.get("skills", [])
        candidate.experience_years = parsed.get("experience_years", 0)
        candidate.education = parsed.get("education", [])
        candidate.work_experience = parsed.get("work_experience", [])
        candidate.projects = parsed.get("projects", [])
        candidate.certifications = parsed.get("certifications", [])
        candidate.languages = parsed.get("languages", [])
        if not candidate.phone and parsed.get("phone"):
            candidate.phone = parsed["phone"]
        if not candidate.location and parsed.get("location"):
            candidate.location = parsed["location"]
        candidate.linkedin_url = parsed.get("linkedin_url")
        candidate.github_url = parsed.get("github_url")

        # Run Categorization Agent
        cat_result = await categorization_agent.categorize_candidate(
            skills=candidate.skills,
            work_experience=candidate.work_experience,
            projects=candidate.projects,
        )
        if not cat_result.get("parse_error"):
            candidate.department = cat_result.get("primary_department", Department.unknown)

        # Run Summary Agent
        profile_data = {
            "name": f"{candidate.first_name} {candidate.last_name}",
            "skills": candidate.skills,
            "experience_years": candidate.experience_years,
            "work_experience": candidate.work_experience,
            "education": candidate.education,
            "projects": candidate.projects,
            "certifications": candidate.certifications,
            "department": candidate.department,
        }
        summary_result = await summary_agent.generate_summary(profile_data)
        if not summary_result.get("parse_error"):
            candidate.ai_summary = summary_result.get("summary")

        # Save parsed data to resume
        await resume_mcp.save_parsed_data(resume_id, parsed)

    await db.commit()

    await log_action(
        db,
        "resume_upload",
        user_id=current_user.id,
        resource_type="candidate",
        resource_id=candidate.id,
        details={"filename": file.filename, "is_reapplicant": is_reapplicant},
    )

    # If reapplicant, trigger intelligence analysis
    reapplicant_intel = None
    if is_reapplicant:
        reapplicant_intel = await intelligence_agent.analyze_reapplicant(candidate.id)

    return {
        "candidate_id": candidate.id,
        "resume_id": resume_id,
        "is_reapplicant": is_reapplicant,
        "parsed_successfully": not parsed.get("parse_error"),
        "department": candidate.department,
        "ai_summary": candidate.ai_summary,
        "reapplicant_intelligence": reapplicant_intel,
    }


@router.get("/{candidate_id}")
async def get_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    perm = security_agent.can_view_candidate(current_user.role, candidate.department or "Unknown")
    if not perm["allowed"]:
        raise HTTPException(status_code=403, detail=perm["reason"])

    await log_action(db, "resume_view", user_id=current_user.id, resource_type="candidate", resource_id=candidate_id)

    return {
        "id": candidate.id,
        "first_name": candidate.first_name,
        "last_name": candidate.last_name,
        "email": candidate.email,
        "phone": candidate.phone,
        "location": candidate.location,
        "linkedin_url": candidate.linkedin_url,
        "github_url": candidate.github_url,
        "skills": candidate.skills or [],
        "experience_years": candidate.experience_years,
        "education": candidate.education or [],
        "work_experience": candidate.work_experience or [],
        "projects": candidate.projects or [],
        "certifications": candidate.certifications or [],
        "department": candidate.department,
        "status": candidate.status,
        "ai_summary": candidate.ai_summary,
        "match_score": candidate.match_score,
        "strengths": candidate.strengths or [],
        "skill_gaps": candidate.skill_gaps or [],
        "ai_recommendation": candidate.ai_recommendation,
        "is_reapplicant": candidate.is_reapplicant,
        "reapplication_count": candidate.reapplication_count,
        "scheduling_preferences": candidate.scheduling_preferences or {},
        "communication_history": candidate.communication_history or [],
        "created_at": candidate.created_at.isoformat() if candidate.created_at else None,
    }


@router.patch("/{candidate_id}/status")
async def update_status(
    candidate_id: int,
    data: StatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    old_status = candidate.status
    candidate.status = data.status
    await log_action(
        db, "candidate_status_update",
        user_id=current_user.id,
        resource_type="candidate",
        resource_id=candidate_id,
        details={"old_status": str(old_status), "new_status": str(data.status), "notes": data.notes},
    )
    return {"success": True, "candidate_id": candidate_id, "status": data.status}


@router.post("/{candidate_id}/screen")
async def screen_candidate(
    candidate_id: int,
    job_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    from app.models.job import Job
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    job_result = await db.execute(select(Job).where(Job.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    screening = await screening_agent.screen_candidate(
        candidate_profile={
            "name": f"{candidate.first_name} {candidate.last_name}",
            "skills": candidate.skills or [],
            "experience_years": candidate.experience_years,
            "education": candidate.education or [],
            "work_experience": candidate.work_experience or [],
            "projects": candidate.projects or [],
            "certifications": candidate.certifications or [],
        },
        job_description=job.description,
        required_skills=job.required_skills or [],
        min_experience_years=job.min_experience_years or 0,
    )

    if not screening.get("parse_error"):
        candidate.match_score = screening.get("match_score")
        candidate.strengths = screening.get("strengths", [])
        candidate.skill_gaps = screening.get("skill_gaps", [])
        candidate.ai_recommendation = screening.get("overall_summary")

    await log_action(db, "candidate_screened", user_id=current_user.id, resource_type="candidate", resource_id=candidate_id)
    return screening


@router.get("/{candidate_id}/history")
async def get_candidate_history(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    from app.mcp.candidate_mcp import candidate_mcp
    history = await candidate_mcp.get_candidate_history(candidate_id)
    if candidate_id and history.get("total_applications", 0) > 1:
        intel = await intelligence_agent.analyze_reapplicant(candidate_id)
        history["intelligence_report"] = intel
    return history


@router.delete("/{candidate_id}", status_code=200)
async def delete_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_hr),
):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    name = f"{candidate.first_name} {candidate.last_name}"
    await db.delete(candidate)
    await log_action(
        db, "candidate_deleted",
        user_id=current_user.id,
        resource_type="candidate",
        resource_id=candidate_id,
        details={"name": name, "email": candidate.email},
    )
    return {"success": True, "deleted_id": candidate_id}


@router.patch("/{candidate_id}/scheduling-preferences")
async def update_scheduling_preferences(
    candidate_id: int,
    preferences: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    from app.mcp.candidate_mcp import candidate_mcp
    return await candidate_mcp.update_scheduling_preferences(candidate_id, preferences)
