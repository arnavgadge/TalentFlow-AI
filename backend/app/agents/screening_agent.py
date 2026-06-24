"""
Screening Agent — compares candidate profile against a Job Description
and produces a match score, strengths, gaps, and recommendation.
"""
from typing import Dict, Any, List
from app.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are a senior technical recruiter and screening expert.
You analyze candidate profiles against job descriptions with deep technical knowledge.
You provide fair, unbiased, objective assessments based purely on skills and experience.
Always provide concrete, actionable analysis."""


class ScreeningAgent(BaseAgent):
    name = "ScreeningAgent"
    description = "Screens candidates against job descriptions, produces match scores and recommendations"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def screen_candidate(
        self,
        candidate_profile: Dict[str, Any],
        job_description: str,
        required_skills: List[str],
        min_experience_years: float = 0,
    ) -> Dict[str, Any]:
        prompt = f"""Analyze this candidate against the job description and return a detailed screening assessment.

CANDIDATE PROFILE:
Name: {candidate_profile.get('name', 'Unknown')}
Skills: {', '.join(candidate_profile.get('skills', []))}
Experience Years: {candidate_profile.get('experience_years', 0)}
Education: {candidate_profile.get('education', [])}
Work Experience: {candidate_profile.get('work_experience', [])}
Projects: {candidate_profile.get('projects', [])}
Certifications: {candidate_profile.get('certifications', [])}

JOB DESCRIPTION:
{job_description}

REQUIRED SKILLS: {', '.join(required_skills)}
MINIMUM EXPERIENCE: {min_experience_years} years

Return JSON:
{{
  "match_score": 0.0,
  "recommendation": "Strong Yes / Yes / Maybe / No",
  "strengths": ["strength1", "strength2"],
  "skill_gaps": ["missing_skill1", "missing_skill2"],
  "skill_match": {{
    "matched": ["skill1"],
    "missing": ["skill2"]
  }},
  "experience_assessment": "string",
  "education_assessment": "string",
  "overall_summary": "2-3 sentence recruiter-ready summary",
  "red_flags": ["flag1"],
  "interview_focus_areas": ["area1", "area2"]
}}

match_score should be 0.0 to 100.0."""
        return await self.generate_json(prompt)


screening_agent = ScreeningAgent()
