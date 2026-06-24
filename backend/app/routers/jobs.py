from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from app.core.database import get_db
from app.core.security import get_current_user, require_hr, require_recruiter
from app.models.job import Job, JobStatus, ExperienceLevel
from app.models.user import User
from app.services.audit_service import log_action

router = APIRouter(prefix="/jobs", tags=["Jobs"])


class JobCreate(BaseModel):
    title: str
    department: str
    description: str
    requirements: str
    required_skills: List[str] = []
    nice_to_have_skills: List[str] = []
    experience_level: ExperienceLevel = ExperienceLevel.mid
    min_experience_years: float = 0
    location: Optional[str] = None
    remote_allowed: bool = False
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None


class JobUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    required_skills: Optional[List[str]] = None
    status: Optional[JobStatus] = None


@router.get("")
async def list_jobs(
    status: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Job)
    if status:
        stmt = stmt.where(Job.status == status)
    if department:
        stmt = stmt.where(Job.department == department)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar()
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(stmt)
    jobs = result.scalars().all()

    return {
        "total": total,
        "jobs": [
            {
                "id": j.id,
                "title": j.title,
                "department": j.department,
                "status": j.status,
                "experience_level": j.experience_level,
                "min_experience_years": j.min_experience_years,
                "required_skills": j.required_skills or [],
                "location": j.location,
                "remote_allowed": j.remote_allowed,
                "created_at": j.created_at.isoformat() if j.created_at else None,
            }
            for j in jobs
        ],
    }


@router.post("", status_code=201)
async def create_job(
    data: JobCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_hr),
):
    job = Job(
        title=data.title,
        department=data.department,
        description=data.description,
        requirements=data.requirements,
        required_skills=data.required_skills,
        nice_to_have_skills=data.nice_to_have_skills,
        experience_level=data.experience_level,
        min_experience_years=data.min_experience_years,
        location=data.location,
        remote_allowed=data.remote_allowed,
        salary_min=data.salary_min,
        salary_max=data.salary_max,
        created_by_id=current_user.id,
    )
    db.add(job)
    await db.flush()
    await log_action(db, "job_created", user_id=current_user.id, resource_type="job", resource_id=job.id)
    return {"job_id": job.id, "title": job.title, "message": "Job created successfully"}


@router.get("/{job_id}")
async def get_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "title": job.title,
        "department": job.department,
        "description": job.description,
        "requirements": job.requirements,
        "required_skills": job.required_skills or [],
        "nice_to_have_skills": job.nice_to_have_skills or [],
        "experience_level": job.experience_level,
        "min_experience_years": job.min_experience_years,
        "location": job.location,
        "remote_allowed": job.remote_allowed,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "status": job.status,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }


@router.patch("/{job_id}")
async def update_job(
    job_id: int,
    data: JobUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_hr),
):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(job, field, value)

    await log_action(db, "job_updated", user_id=current_user.id, resource_type="job", resource_id=job_id)
    return {"message": "Job updated", "job_id": job_id}
