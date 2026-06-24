"""
Candidate MCP Server — exposes candidate profile and history tools
for consumption by ADK agents via tool calls.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.candidate import Candidate, CandidateStatus, Department
from app.models.application import Application, ApplicationHistory
from app.core.database import AsyncSessionLocal
import json


class CandidateMCP:
    """MCP-style tool provider for candidate data."""

    @staticmethod
    async def get_candidate_profile(candidate_id: int) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
            candidate = result.scalar_one_or_none()
            if not candidate:
                return {"error": f"Candidate {candidate_id} not found"}
            return {
                "id": candidate.id,
                "name": f"{candidate.first_name} {candidate.last_name}",
                "email": candidate.email,
                "phone": candidate.phone,
                "location": candidate.location,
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
            }

    @staticmethod
    async def get_candidate_history(candidate_id: int) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(ApplicationHistory)
                .where(ApplicationHistory.candidate_id == candidate_id)
                .order_by(ApplicationHistory.application_date.desc())
            )
            history = result.scalars().all()
            return {
                "candidate_id": candidate_id,
                "total_applications": len(history),
                "history": [
                    {
                        "id": h.id,
                        "job_title": h.job_title,
                        "application_date": h.application_date.isoformat() if h.application_date else None,
                        "outcome": h.outcome,
                        "rejection_reason": h.rejection_reason,
                        "interview_feedback": h.interview_feedback or [],
                        "skills_at_time": h.skills_at_time or [],
                        "certifications_at_time": h.certifications_at_time or [],
                        "match_score_at_time": h.match_score_at_time,
                        "ai_growth_analysis": h.ai_growth_analysis,
                    }
                    for h in history
                ],
            }

    @staticmethod
    async def search_candidates(
        query: Optional[str] = None,
        department: Optional[str] = None,
        status: Optional[str] = None,
        min_experience: Optional[float] = None,
        skills: Optional[List[str]] = None,
        limit: int = 20,
    ) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            stmt = select(Candidate)
            filters = []
            if department:
                filters.append(Candidate.department == department)
            if status:
                filters.append(Candidate.status == status)
            if filters:
                stmt = stmt.where(and_(*filters))
            stmt = stmt.limit(limit)
            result = await db.execute(stmt)
            candidates = result.scalars().all()

            # Post-filter by skills and experience in Python (for flexibility)
            if min_experience is not None:
                candidates = [c for c in candidates if (c.experience_years or 0) >= min_experience]
            if skills:
                skill_set = {s.lower() for s in skills}
                candidates = [
                    c for c in candidates
                    if skill_set.intersection({s.lower() for s in (c.skills or [])})
                ]
            if query:
                q = query.lower()
                candidates = [
                    c for c in candidates
                    if q in f"{c.first_name} {c.last_name} {c.email}".lower()
                    or q in (c.ai_summary or "").lower()
                ]

            return {
                "total": len(candidates),
                "candidates": [
                    {
                        "id": c.id,
                        "name": f"{c.first_name} {c.last_name}",
                        "email": c.email,
                        "department": c.department,
                        "status": c.status,
                        "skills": c.skills or [],
                        "experience_years": c.experience_years,
                        "match_score": c.match_score,
                        "ai_summary": c.ai_summary,
                    }
                    for c in candidates
                ],
            }

    @staticmethod
    async def update_candidate_status(candidate_id: int, status: str, notes: Optional[str] = None) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
            candidate = result.scalar_one_or_none()
            if not candidate:
                return {"error": f"Candidate {candidate_id} not found"}
            candidate.status = status
            await db.commit()
            return {"success": True, "candidate_id": candidate_id, "new_status": status}

    @staticmethod
    async def update_scheduling_preferences(candidate_id: int, preferences: Dict[str, Any]) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
            candidate = result.scalar_one_or_none()
            if not candidate:
                return {"error": f"Candidate {candidate_id} not found"}
            current = candidate.scheduling_preferences or {}
            current.update(preferences)
            candidate.scheduling_preferences = current
            await db.commit()
            return {"success": True, "preferences": current}

    @staticmethod
    async def add_communication_history(candidate_id: int, communication: Dict[str, Any]) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
            candidate = result.scalar_one_or_none()
            if not candidate:
                return {"error": f"Candidate {candidate_id} not found"}
            history = candidate.communication_history or []
            history.append(communication)
            candidate.communication_history = history
            await db.commit()
            return {"success": True, "total_communications": len(history)}


# Singleton
candidate_mcp = CandidateMCP()
