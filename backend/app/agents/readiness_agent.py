"""
Interview Readiness Agent — generates comprehensive interviewer preparation briefs.
"""
from typing import Dict, Any
from app.agents.base_agent import BaseAgent
from app.mcp.candidate_mcp import candidate_mcp

SYSTEM_PROMPT = """You are a senior talent acquisition specialist creating interview preparation materials.
Your briefs help interviewers conduct focused, productive interviews.
Generate practical, specific questions tailored to the candidate's background and the role requirements."""


class ReadinessAgent(BaseAgent):
    name = "ReadinessAgent"
    description = "Generates interviewer preparation briefs with custom questions"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def generate_preparation_brief(
        self,
        candidate_id: int,
        job_title: str,
        job_description: str,
        interview_type: str,
    ) -> Dict[str, Any]:
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        if "error" in profile:
            return profile

        history = await candidate_mcp.get_candidate_history(candidate_id)

        prompt = f"""Create a comprehensive interview preparation brief for the interviewer.

CANDIDATE:
Name: {profile.get('name')}
Summary: {profile.get('ai_summary', 'No summary available')}
Skills: {profile.get('skills', [])}
Experience: {profile.get('experience_years', 0)} years
Work Experience: {profile.get('work_experience', [])}
Projects: {profile.get('projects', [])}
Certifications: {profile.get('certifications', [])}
Strengths: {profile.get('strengths', [])}
Skill Gaps: {profile.get('skill_gaps', [])}
Match Score: {profile.get('match_score', 'N/A')}

JOB: {job_title}
DESCRIPTION: {job_description[:500]}

INTERVIEW TYPE: {interview_type}

PREVIOUS APPLICATION HISTORY:
{history.get('history', [])}

Return JSON:
{{
  "candidate_summary": "2-3 sentence brief for interviewer",
  "key_strengths": ["strength1", "strength2", "strength3"],
  "areas_of_concern": ["concern1", "concern2"],
  "suggested_questions": [
    {{"category": "Technical", "question": "string", "why_ask": "string"}},
    {{"category": "Behavioral", "question": "string", "why_ask": "string"}},
    {{"category": "Culture Fit", "question": "string", "why_ask": "string"}},
    {{"category": "Projects", "question": "string", "why_ask": "string"}},
    {{"category": "Growth", "question": "string", "why_ask": "string"}}
  ],
  "red_flags_to_probe": ["flag1"],
  "previous_application_notes": "string about past applications if any",
  "recommended_interview_focus": "string",
  "time_allocation": {{
    "introduction": "5 min",
    "technical_depth": "25 min",
    "projects_discussion": "15 min",
    "behavioral": "10 min",
    "candidate_questions": "5 min"
  }}
}}"""
        return await self.generate_json(prompt)


readiness_agent = ReadinessAgent()
