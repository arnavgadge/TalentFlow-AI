"""
Calendar MCP Server — handles interview scheduling via Google Calendar API.
"""
import json
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from app.core.config import settings

try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    HAS_GOOGLE = True
except ImportError:
    HAS_GOOGLE = False


def _build_calendar_service():
    if not HAS_GOOGLE or not settings.CALENDAR_REFRESH_TOKEN:
        return None
    creds = Credentials(
        token=None,
        refresh_token=settings.CALENDAR_REFRESH_TOKEN,
        client_id=settings.CALENDAR_CLIENT_ID,
        client_secret=settings.CALENDAR_CLIENT_SECRET,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/calendar"],
    )
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


class CalendarMCP:

    @staticmethod
    async def create_interview_event(
        title: str,
        description: str,
        start_time: datetime,
        duration_minutes: int,
        attendee_emails: List[str],
        location: Optional[str] = "Google Meet",
    ) -> Dict[str, Any]:
        service = _build_calendar_service()
        end_time = start_time + timedelta(minutes=duration_minutes)

        event_body = {
            "summary": title,
            "description": description,
            "start": {"dateTime": start_time.isoformat(), "timeZone": "UTC"},
            "end": {"dateTime": end_time.isoformat(), "timeZone": "UTC"},
            "attendees": [{"email": email} for email in attendee_emails],
            "conferenceData": {
                "createRequest": {
                    "requestId": f"talentflow-{int(start_time.timestamp())}",
                    "conferenceSolutionKey": {"type": "hangoutsMeet"},
                }
            },
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {"method": "email", "minutes": 24 * 60},
                    {"method": "popup", "minutes": 30},
                ],
            },
        }
        if location:
            event_body["location"] = location

        if not service:
            # Mock response for development
            return {
                "event_id": f"mock_event_{int(start_time.timestamp())}",
                "meeting_link": "https://meet.google.com/mock-link",
                "status": "mock_created",
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
            }

        try:
            event = (
                service.events()
                .insert(
                    calendarId="primary",
                    body=event_body,
                    conferenceDataVersion=1,
                    sendUpdates="all",
                )
                .execute()
            )
            meet_link = ""
            if "conferenceData" in event:
                entry_points = event["conferenceData"].get("entryPoints", [])
                for ep in entry_points:
                    if ep.get("entryPointType") == "video":
                        meet_link = ep.get("uri", "")
            return {
                "event_id": event["id"],
                "meeting_link": meet_link,
                "status": "created",
                "html_link": event.get("htmlLink", ""),
            }
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    async def cancel_event(event_id: str) -> Dict[str, Any]:
        service = _build_calendar_service()
        if not service:
            return {"success": True, "status": "mock_cancelled", "event_id": event_id}
        try:
            service.events().delete(calendarId="primary", eventId=event_id, sendUpdates="all").execute()
            return {"success": True, "event_id": event_id}
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    async def get_available_slots(
        interviewer_email: str,
        date: datetime,
        duration_minutes: int = 60,
    ) -> Dict[str, Any]:
        """Returns available slots for a given day (simplified heuristic)."""
        # Business hours 9am-6pm UTC
        slots = []
        base = date.replace(hour=9, minute=0, second=0, microsecond=0, tzinfo=timezone.utc)
        for hour_offset in range(0, 9):  # 9am to 5pm
            slot_start = base + timedelta(hours=hour_offset)
            slot_end = slot_start + timedelta(minutes=duration_minutes)
            slots.append({
                "start": slot_start.isoformat(),
                "end": slot_end.isoformat(),
                "available": True,
            })
        return {"interviewer_email": interviewer_email, "date": date.date().isoformat(), "slots": slots}


calendar_mcp = CalendarMCP()
