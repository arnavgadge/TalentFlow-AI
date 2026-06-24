"""
Scheduling Agent — creates interview schedules using Calendar MCP.
Respects candidate memory (scheduling preferences, unavailability).
"""
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.agents.base_agent import BaseAgent
from app.mcp.calendar_mcp import calendar_mcp
from app.mcp.candidate_mcp import candidate_mcp
from app.models.interview import Interview, InterviewStatus, InterviewType
from app.models.user import User
from app.core.database import AsyncSessionLocal

SYSTEM_PROMPT = """You are an expert interview scheduling coordinator.
You find optimal interview times that respect candidate preferences, interviewer availability, and business constraints.
Always check candidate scheduling preferences before proposing times."""


class SchedulingAgent(BaseAgent):
    name = "SchedulingAgent"
    description = "Schedules interviews using Calendar MCP, respects candidate memory preferences"

    def __init__(self):
        super().__init__(system_prompt=SYSTEM_PROMPT)

    async def schedule_interview(
        self,
        candidate_id: int,
        interviewer_id: int,
        job_id: int,
        application_id: Optional[int],
        interview_type: str,
        preferred_date: Optional[datetime] = None,
        duration_minutes: int = 60,
    ) -> Dict[str, Any]:
        # Fetch candidate and preferences
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        if "error" in profile:
            return profile

        preferences = profile.get("scheduling_preferences", {})
        unavailable_days = preferences.get("unavailable_days", [])  # e.g. ["Tuesday"]
        preferred_time = preferences.get("preferred_time", "morning")

        # Determine scheduling date
        target_date = preferred_date or (datetime.now(timezone.utc) + timedelta(days=3))

        # Avoid unavailable days
        day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        attempts = 0
        while target_date.strftime("%A") in unavailable_days and attempts < 7:
            target_date += timedelta(days=1)
            attempts += 1

        # Set time based on preference
        hour = 10  # default morning
        if preferred_time == "afternoon":
            hour = 14
        elif preferred_time == "evening":
            hour = 17
        scheduled_at = target_date.replace(hour=hour, minute=0, second=0, microsecond=0, tzinfo=timezone.utc)

        # Fetch interviewer email
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(User).where(User.id == interviewer_id))
            interviewer = result.scalar_one_or_none()
            interviewer_email = interviewer.email if interviewer else ""
            interviewer_name = interviewer.full_name if interviewer else "Interviewer"

        # Create calendar event
        calendar_result = await calendar_mcp.create_interview_event(
            title=f"TalentFlow Interview: {profile['name']} — {interview_type}",
            description=f"Interview for candidate {profile['name']} (ID: {candidate_id})",
            start_time=scheduled_at,
            duration_minutes=duration_minutes,
            attendee_emails=[profile["email"], interviewer_email],
        )

        # Save interview to DB
        async with AsyncSessionLocal() as db:
            interview = Interview(
                candidate_id=candidate_id,
                application_id=application_id,
                job_id=job_id,
                interviewer_id=interviewer_id,
                interview_type=interview_type,
                status=InterviewStatus.scheduled,
                scheduled_at=scheduled_at,
                duration_minutes=duration_minutes,
                meeting_link=calendar_result.get("meeting_link", ""),
                google_calendar_event_id=calendar_result.get("event_id", ""),
            )
            db.add(interview)
            await db.commit()
            await db.refresh(interview)
            interview_id = interview.id

        return {
            "success": True,
            "interview_id": interview_id,
            "scheduled_at": scheduled_at.isoformat(),
            "interviewer": interviewer_name,
            "meeting_link": calendar_result.get("meeting_link", ""),
            "calendar_event_id": calendar_result.get("event_id", ""),
            "candidate_preferences_respected": {
                "unavailable_days_avoided": unavailable_days,
                "preferred_time": preferred_time,
            },
        }

    async def get_candidate_availability_analysis(self, candidate_id: int) -> Dict[str, Any]:
        profile = await candidate_mcp.get_candidate_profile(candidate_id)
        preferences = profile.get("scheduling_preferences", {})
        prompt = f"""Analyze these scheduling preferences and suggest optimal interview times.

CANDIDATE: {profile.get('name')}
PREFERENCES: {preferences}
COMMUNICATION HISTORY: {profile.get('communication_history', [])[-3:]}

Return JSON:
{{
  "optimal_days": ["Monday", "Wednesday"],
  "optimal_time": "morning",
  "constraints": ["Unavailable Tuesdays"],
  "recommendation": "string"
}}"""
        return await self.generate_json(prompt)


scheduling_agent = SchedulingAgent()
