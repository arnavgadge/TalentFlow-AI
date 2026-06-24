"""
HR Copilot Agent — natural language query interface for HR users.
Translates NL questions into structured database queries.
"""
from typing import Dict, Any
from app.agents.base_agent import BaseAgent
from app.mcp.candidate_mcp import candidate_mcp

SYSTEM_PROMPT = """You are TalentFlow AI's HR Copilot — an intelligent assistant for HR professionals.
You help HR teams query candidate data using natural language.
You are knowledgeable about recruitment, hiring, and talent acquisition.
Always provide actionable insights alongside data retrieval.
Be concise, professional, and proactive in your suggestions."""


class CopilotAgent(BaseAgent):
    name = "HRCopilotAgent"
    description = "Natural language HR query interface — answers HR questions about candidates and pipeline"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def answer_query(self, query: str, user_role: str) -> Dict[str, Any]:
        """Process a natural language HR query and return results + insights."""
        # First, parse the query to extract search parameters
        parse_prompt = f"""Parse this HR query and extract search parameters.

QUERY: "{query}"

Return JSON with search intent:
{{
  "intent": "search_candidates / get_statistics / get_interviews / get_pipeline / general_question",
  "filters": {{
    "department": null,
    "status": null,
    "skills": [],
    "min_experience": null,
    "query_text": null
  }},
  "time_range": null,
  "sort_by": "match_score",
  "explanation": "what this query is asking for"
}}"""
        parsed = await self.generate_json(parse_prompt)

        if parsed.get("parse_error"):
            parsed = {"intent": "search_candidates", "filters": {"query_text": query}}

        intent = parsed.get("intent", "search_candidates")
        filters = parsed.get("filters", {})

        # Execute the appropriate data retrieval
        data = {}
        if intent == "search_candidates":
            data = await candidate_mcp.search_candidates(
                query=filters.get("query_text"),
                department=filters.get("department"),
                status=filters.get("status"),
                skills=filters.get("skills") or None,
                min_experience=filters.get("min_experience"),
                limit=20,
            )
        elif intent == "get_statistics":
            data = await self._get_statistics()

        # Generate a natural language response
        response_prompt = f"""The HR user asked: "{query}"

DATA RETRIEVED:
{data}

PARSED INTENT: {parsed.get('explanation', '')}

Generate a helpful, professional response that:
1. Directly answers the question
2. Highlights key insights
3. Suggests next actions if appropriate

Return JSON:
{{
  "answer": "Natural language answer to the question",
  "key_findings": ["finding1", "finding2"],
  "suggested_actions": ["action1"],
  "data_summary": "brief summary of returned data",
  "candidates": {data.get('candidates', [])},
  "total_found": {data.get('total', 0)}
}}"""
        response = await self.generate_json(response_prompt)
        response["raw_data"] = data
        response["query"] = query
        response["intent"] = intent
        return response

    async def _get_statistics(self) -> Dict[str, Any]:
        """Get pipeline statistics for statistical queries."""
        from app.core.database import AsyncSessionLocal
        from app.models.candidate import Candidate, Department, CandidateStatus
        from sqlalchemy import select, func

        async with AsyncSessionLocal() as db:
            total = (await db.execute(select(func.count(Candidate.id)))).scalar()
            by_status = {}
            for status in CandidateStatus:
                count = (
                    await db.execute(
                        select(func.count(Candidate.id)).where(Candidate.status == status)
                    )
                ).scalar()
                by_status[status.value] = count

        return {"total_candidates": total, "by_status": by_status}

    async def chat(self, messages: list, user_role: str) -> Dict[str, Any]:
        """Multi-turn conversation support."""
        if not messages:
            return {"error": "No messages provided"}
        latest = messages[-1].get("content", "")
        return await self.answer_query(latest, user_role)


copilot_agent = CopilotAgent()
