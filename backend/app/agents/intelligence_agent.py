"""
Candidate Intelligence Agent — tracks candidate history across hiring cycles
and provides growth analysis for reapplicants.
"""
from typing import Dict, Any, Optional
from datetime import datetime
from sqlalchemy import select
from app.agents.base_agent import BaseAgent
from app.mcp.candidate_mcp import candidate_mcp
from app.models.application import ApplicationHistory
from app.models.candidate import Candidate
from app.core.database import AsyncSessionLocal

SYSTEM_PROMPT = """You are a talent intelligence analyst specializing in candidate growth tracking.
You analyze candidate progress across multiple application cycles and identify genuine skill improvements.
You provide fair, data-driven assessments of candidate growth and updated hiring recommendations."""


class IntelligenceAgent(BaseAgent):
    name = "IntelligenceAgent"
    description = "Tracks candidate history across hiring cycles, provides reapplication intelligence"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def analyze_reapplicant(self, candidate_id: int) -> Dict[str, Any]:
        """Generate comprehensive reapplication intelligence report."""
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        if "error" in profile:
            return profile

        history = await candidate_mcp.get_candidate_history(candidate_id)
        if not history.get("history"):
            return {"is_reapplicant": False, "message": "First-time applicant"}

        prompt = f"""Analyze this candidate's growth and reapplication.

CURRENT PROFILE:
Name: {profile.get('name')}
Current Skills: {profile.get('skills', [])}
Current Experience: {profile.get('experience_years', 0)} years
Current Certifications: {profile.get('certifications', [])}
Current Projects: {profile.get('projects', [])}

APPLICATION HISTORY:
{history.get('history', [])}

Analyze:
1. What skills have been added since last application?
2. What certifications were earned?
3. Were previous rejection reasons addressed?
4. How much has the candidate grown?
5. Updated hiring recommendation

Return JSON:
{{
  "application_count": 0,
  "first_application_date": "YYYY-MM-DD",
  "previous_rejection_reasons": ["reason1"],
  "new_skills_since_last_application": ["skill1", "skill2"],
  "new_certifications": ["cert1"],
  "growth_assessment": "Significant/Moderate/Minimal/No growth",
  "addressed_concerns": ["concern that was fixed"],
  "unaddressed_concerns": ["concern still present"],
  "growth_timeline": [
    {{"period": "2024-2025", "development": "Added system design experience"}}
  ],
  "updated_recommendation": "Strong Yes / Yes / Maybe / No",
  "recommendation_change": "Upgraded / Same / Downgraded",
  "recruiter_note": "2-3 sentence note for the recruiter about this reapplicant",
  "ai_growth_analysis": "Detailed paragraph about candidate's professional growth"
}}"""
        result = await self.generate_json(prompt)

        # Save growth analysis back to history entries
        if not result.get("parse_error"):
            await self._update_history_growth_analysis(candidate_id, result.get("ai_growth_analysis", ""))

        return result

    async def record_application_outcome(
        self,
        candidate_id: int,
        job_id: Optional[int],
        job_title: str,
        outcome: str,
        rejection_reason: Optional[str] = None,
        interview_feedback: Optional[list] = None,
        match_score: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Record the outcome of a completed application for future intelligence."""
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        if "error" in profile:
            return profile

        async with AsyncSessionLocal() as db:
            history_entry = ApplicationHistory(
                candidate_id=candidate_id,
                job_id=job_id,
                job_title=job_title,
                application_date=datetime.utcnow(),
                outcome=outcome,
                rejection_reason=rejection_reason,
                interview_feedback=interview_feedback or [],
                skills_at_time=profile.get("skills", []),
                certifications_at_time=profile.get("certifications", []),
                match_score_at_time=match_score,
            )
            db.add(history_entry)

            # Update candidate reapplication flag
            result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
            candidate = result.scalar_one_or_none()
            if candidate:
                candidate.reapplication_count = (candidate.reapplication_count or 0) + 1
                if candidate.reapplication_count > 1:
                    candidate.is_reapplicant = True

            await db.commit()
            return {"success": True, "history_recorded": True, "candidate_id": candidate_id}

    async def _update_history_growth_analysis(self, candidate_id: int, analysis: str):
        async with AsyncSessionLocal() as db:
            from sqlalchemy import select, desc
            result = await db.execute(
                select(ApplicationHistory)
                .where(ApplicationHistory.candidate_id == candidate_id)
                .order_by(ApplicationHistory.application_date.desc())
                .limit(1)
            )
            latest = result.scalar_one_or_none()
            if latest:
                latest.ai_growth_analysis = analysis
                await db.commit()


intelligence_agent = IntelligenceAgent()
