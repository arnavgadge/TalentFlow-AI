"""
Resume Agent — parses raw resume text into a structured candidate profile.
"""
from typing import Dict, Any
from app.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are an expert HR Resume Parser. Your job is to extract structured information from resume text with high accuracy.

Always extract:
- Personal information (name, email, phone, location, LinkedIn, GitHub)
- Skills (technical and soft, as a flat list)
- Total years of experience (numeric estimate)
- Work experience (company, title, duration, responsibilities as list)
- Education (institution, degree, field, year)
- Projects (name, description, technologies used)
- Certifications (name, issuer, year)
- Languages spoken

Be precise and comprehensive. If something is not present, use null or empty list."""


class ResumeAgent(BaseAgent):
    name = "ResumeAgent"
    description = "Parses resumes and extracts structured candidate profile data"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def parse_resume(self, raw_text: str) -> Dict[str, Any]:
        prompt = f"""Parse the following resume and return a structured JSON object:

RESUME TEXT:
{raw_text}

Return JSON with this exact structure:
{{
  "first_name": "string",
  "last_name": "string",
  "email": "string or null",
  "phone": "string or null",
  "location": "string or null",
  "linkedin_url": "string or null",
  "github_url": "string or null",
  "portfolio_url": "string or null",
  "skills": ["skill1", "skill2"],
  "experience_years": 0.0,
  "education": [
    {{"institution": "", "degree": "", "field": "", "year": null}}
  ],
  "work_experience": [
    {{"company": "", "title": "", "start_date": "", "end_date": "", "responsibilities": []}}
  ],
  "projects": [
    {{"name": "", "description": "", "technologies": []}}
  ],
  "certifications": [
    {{"name": "", "issuer": "", "year": null}}
  ],
  "languages": ["English"]
}}"""
        return await self.generate_json(prompt)


resume_agent = ResumeAgent()
