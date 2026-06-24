"""
Categorization Agent — classifies candidates into engineering departments.
"""
from typing import Dict, Any, List
from app.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are a technical talent categorization expert.
Your role is to classify candidates into the correct engineering department based on their skills, experience, and projects.
Be precise and consider primary skills over secondary ones."""

DEPARTMENTS = [
    "Backend Engineering",
    "Frontend Engineering",
    "AI/ML",
    "Data Science",
    "DevOps",
    "Product",
    "QA",
    "Unknown",
]


class CategorizationAgent(BaseAgent):
    name = "CategorizationAgent"
    description = "Classifies candidates into departments based on their technical profile"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def categorize_candidate(
        self,
        skills: List[str],
        work_experience: List[Dict],
        projects: List[Dict],
        job_title_hint: str = "",
    ) -> Dict[str, Any]:
        prompt = f"""Classify this candidate into the most appropriate department.

CANDIDATE SKILLS: {', '.join(skills)}
WORK EXPERIENCE TITLES: {[w.get('title', '') for w in work_experience]}
PROJECT TECHNOLOGIES: {[tech for p in projects for tech in p.get('technologies', [])]}
JOB TITLE HINT: {job_title_hint}

AVAILABLE DEPARTMENTS:
{chr(10).join(f'- {d}' for d in DEPARTMENTS)}

Return JSON:
{{
  "primary_department": "Backend Engineering",
  "confidence": 0.0,
  "reasoning": "string explaining why",
  "secondary_departments": ["Frontend Engineering"],
  "key_signals": ["Python", "FastAPI", "PostgreSQL"]
}}

confidence is 0.0 to 1.0."""
        return await self.generate_json(prompt)


categorization_agent = CategorizationAgent()
