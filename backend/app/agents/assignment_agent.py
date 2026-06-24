"""
Smart Interview Assignment Agent — assigns the best-fit interviewer to a candidate
based on department, expertise, and availability.
"""
from typing import Dict, Any, List, Optional
from sqlalchemy import select
from app.agents.base_agent import BaseAgent
from app.models.user import User, UserRole
from app.core.database import AsyncSessionLocal

SYSTEM_PROMPT = """You are an expert interview coordinator responsible for matching candidates with the most suitable interviewers.
Consider technical expertise alignment, seniority match, and department fit.
Backend candidates → Backend interviewers. AI candidates → ML interviewers. Frontend → Frontend."""

DEPARTMENT_TO_ROLE = {
    "Backend Engineering": UserRole.backend_interviewer,
    "Frontend Engineering": UserRole.frontend_interviewer,
    "AI/ML": UserRole.backend_interviewer,
    "Data Science": UserRole.backend_interviewer,
    "DevOps": UserRole.backend_interviewer,
    "Product": UserRole.hr,
    "QA": UserRole.backend_interviewer,
}


class AssignmentAgent(BaseAgent):
    name = "AssignmentAgent"
    description = "Assigns best-fit interviewers to candidates based on department and expertise"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def assign_interviewer(
        self,
        candidate_profile: Dict[str, Any],
        available_interviewer_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        department = candidate_profile.get("department", "Unknown")
        required_role = DEPARTMENT_TO_ROLE.get(department, UserRole.backend_interviewer)

        async with AsyncSessionLocal() as db:
            stmt = select(User).where(User.role == required_role, User.is_active == True)
            result = await db.execute(stmt)
            interviewers = result.scalars().all()

        if available_interviewer_ids:
            interviewers = [i for i in interviewers if i.id in available_interviewer_ids]

        if not interviewers:
            # Fallback to HR
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(User).where(User.role.in_([UserRole.hr, UserRole.admin]), User.is_active == True)
                )
                interviewers = result.scalars().all()

        if not interviewers:
            return {"error": "No available interviewers found"}

        # Use AI to pick the best match
        interviewer_list = [
            {"id": i.id, "name": i.full_name, "department": i.department, "role": i.role}
            for i in interviewers
        ]

        prompt = f"""Select the best interviewer for this candidate.

CANDIDATE:
Department: {department}
Skills: {candidate_profile.get('skills', [])}
Experience: {candidate_profile.get('experience_years', 0)} years

AVAILABLE INTERVIEWERS:
{interviewer_list}

Return JSON:
{{
  "assigned_interviewer_id": 1,
  "assigned_interviewer_name": "string",
  "reasoning": "why this interviewer is best",
  "match_quality": "excellent/good/acceptable"
}}"""
        result = await self.generate_json(prompt)

        # Validate the returned ID is in our list
        valid_ids = {i["id"] for i in interviewer_list}
        if result.get("assigned_interviewer_id") not in valid_ids:
            result["assigned_interviewer_id"] = interviewers[0].id
            result["assigned_interviewer_name"] = interviewers[0].full_name
            result["reasoning"] = "Fallback: first available interviewer selected"

        return result


assignment_agent = AssignmentAgent()
