"""
Communication Agent — orchestrates candidate email communications via Email MCP.
"""
from typing import Dict, Any, Optional
from datetime import datetime
from app.agents.base_agent import BaseAgent
from app.mcp.email_mcp import email_mcp
from app.mcp.candidate_mcp import candidate_mcp

SYSTEM_PROMPT = """You are a professional HR communications specialist.
You draft personalized, empathetic, and professional emails to candidates.
Always maintain a warm yet professional tone. Be specific and clear about next steps."""


class CommunicationAgent(BaseAgent):
    name = "CommunicationAgent"
    description = "Sends personalized candidate emails using Email MCP"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def send_shortlist_email(
        self, candidate_id: int, job_title: str
    ) -> Dict[str, Any]:
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        if "error" in profile:
            return profile
        result = await email_mcp.send_template_email(
            template_name="shortlist",
            to_email=profile["email"],
            variables={
                "candidate_name": profile["name"],
                "job_title": job_title,
            },
        )
        await candidate_mcp.add_communication_history(
            candidate_id,
            {
                "type": "shortlist",
                "sent_at": datetime.utcnow().isoformat(),
                "job_title": job_title,
                "status": result.get("status", "sent"),
            },
        )
        return result

    async def send_rejection_email(
        self, candidate_id: int, job_title: str, reason: Optional[str] = None
    ) -> Dict[str, Any]:
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        if "error" in profile:
            return profile
        result = await email_mcp.send_template_email(
            template_name="rejection",
            to_email=profile["email"],
            variables={
                "candidate_name": profile["name"],
                "job_title": job_title,
            },
        )
        await candidate_mcp.add_communication_history(
            candidate_id,
            {
                "type": "rejection",
                "sent_at": datetime.utcnow().isoformat(),
                "job_title": job_title,
                "reason": reason,
                "status": result.get("status", "sent"),
            },
        )
        return result

    async def send_interview_invitation(
        self,
        candidate_id: int,
        job_title: str,
        interview_time: str,
        interview_format: str,
        meeting_link: str,
        duration: int = 60,
    ) -> Dict[str, Any]:
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        if "error" in profile:
            return profile
        result = await email_mcp.send_template_email(
            template_name="interview_invitation",
            to_email=profile["email"],
            variables={
                "candidate_name": profile["name"],
                "job_title": job_title,
                "interview_time": interview_time,
                "interview_format": interview_format,
                "meeting_link": meeting_link,
                "duration": str(duration),
            },
        )
        await candidate_mcp.add_communication_history(
            candidate_id,
            {
                "type": "interview_invitation",
                "sent_at": datetime.utcnow().isoformat(),
                "interview_time": interview_time,
                "status": result.get("status", "sent"),
            },
        )
        return result

    async def send_custom_email(
        self,
        candidate_id: int,
        subject: str,
        context: str,
    ) -> Dict[str, Any]:
        """Generate and send a personalized email using AI."""
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        if "error" in profile:
            return profile

        prompt = f"""Draft a professional HR email to this candidate.

CANDIDATE: {profile['name']}
EMAIL: {profile['email']}
CONTEXT: {context}

Return JSON:
{{
  "subject": "email subject",
  "body": "full email body with greeting and sign-off"
}}"""
        email_content = await self.generate_json(prompt)
        if "parse_error" in email_content:
            return {"error": "Failed to generate email content"}

        result = await email_mcp.send_email(
            to_email=profile["email"],
            subject=email_content.get("subject", subject),
            body=email_content.get("body", context),
        )
        await candidate_mcp.add_communication_history(
            candidate_id,
            {
                "type": "custom",
                "subject": email_content.get("subject", subject),
                "sent_at": datetime.utcnow().isoformat(),
                "status": result.get("status", "sent"),
            },
        )
        return result


communication_agent = CommunicationAgent()
