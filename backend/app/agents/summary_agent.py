"""
Candidate Summary Agent — generates concise, recruiter-friendly candidate summaries.
"""
from typing import Dict, Any
from app.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are an expert HR copywriter specializing in creating concise, accurate candidate summaries for recruiters.
Your summaries are professional, factual, and highlight the most relevant information for hiring decisions.
Never fabricate information. Keep summaries to 2-4 sentences."""


class SummaryAgent(BaseAgent):
    name = "SummaryAgent"
    description = "Generates concise recruiter-friendly candidate summaries"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def generate_summary(self, candidate_profile: Dict[str, Any]) -> Dict[str, Any]:
        prompt = f"""Generate a professional recruiter-facing summary for this candidate.

CANDIDATE:
Name: {candidate_profile.get('name', 'Candidate')}
Experience: {candidate_profile.get('experience_years', 0)} years
Skills: {', '.join(candidate_profile.get('skills', [])[:15])}
Department: {candidate_profile.get('department', 'Unknown')}
Work Experience: {candidate_profile.get('work_experience', [])}
Education: {candidate_profile.get('education', [])}
Projects: {candidate_profile.get('projects', [])}
Certifications: {candidate_profile.get('certifications', [])}
Match Score: {candidate_profile.get('match_score', 'N/A')}
Strengths: {candidate_profile.get('strengths', [])}
Skill Gaps: {candidate_profile.get('skill_gaps', [])}

Return JSON:
{{
  "summary": "2-4 sentence professional summary",
  "headline": "One-line candidate headline (e.g. 'Senior Python Backend Engineer with 5 years FastAPI experience')",
  "key_highlights": ["highlight1", "highlight2", "highlight3"],
  "experience_snapshot": "brief experience description",
  "education_snapshot": "brief education description"
}}"""
        return await self.generate_json(prompt)


summary_agent = SummaryAgent()
