"""
Email MCP Server — sends candidate communications via Gmail API.
"""
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, Optional
from app.core.config import settings

try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    HAS_GOOGLE = True
except ImportError:
    HAS_GOOGLE = False


def _build_gmail_service():
    if not HAS_GOOGLE or not settings.GMAIL_REFRESH_TOKEN:
        return None
    creds = Credentials(
        token=None,
        refresh_token=settings.GMAIL_REFRESH_TOKEN,
        client_id=settings.GMAIL_CLIENT_ID,
        client_secret=settings.GMAIL_CLIENT_SECRET,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/gmail.send"],
    )
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


EMAIL_TEMPLATES = {
    "shortlist": {
        "subject": "Congratulations! You've been shortlisted — {job_title}",
        "body": """Dear {candidate_name},

We are pleased to inform you that your application for the {job_title} position at our organization has been shortlisted.

Our team was impressed by your profile and would like to move forward with the next steps of our recruitment process.

We will be in touch shortly with details about the next round.

Best regards,
TalentFlow AI Recruitment Team""",
    },
    "rejection": {
        "subject": "Update on your application — {job_title}",
        "body": """Dear {candidate_name},

Thank you for your interest in the {job_title} position and for taking the time to apply.

After careful consideration, we have decided to move forward with other candidates whose experience more closely matches our current needs.

We appreciate your interest in our organization and encourage you to apply for future positions that match your skills.

Best regards,
TalentFlow AI Recruitment Team""",
    },
    "interview_invitation": {
        "subject": "Interview Invitation — {job_title}",
        "body": """Dear {candidate_name},

We are delighted to invite you for an interview for the {job_title} position.

Interview Details:
- Date & Time: {interview_time}
- Format: {interview_format}
- Meeting Link: {meeting_link}
- Duration: {duration} minutes

Please confirm your availability by replying to this email.

Best regards,
TalentFlow AI Recruitment Team""",
    },
    "information_request": {
        "subject": "Additional Information Required — {job_title}",
        "body": """Dear {candidate_name},

Thank you for your application for the {job_title} position.

To proceed with your application, we require some additional information:

{information_needed}

Please respond at your earliest convenience.

Best regards,
TalentFlow AI Recruitment Team""",
    },
    "followup": {
        "subject": "Following Up — {job_title} Application",
        "body": """Dear {candidate_name},

We wanted to follow up regarding your application for the {job_title} position.

{followup_message}

Thank you for your patience.

Best regards,
TalentFlow AI Recruitment Team""",
    },
    "meeting_link": {
        "subject": "Today's Interview — Your Meeting Link",
        "body": """Dear {candidate_name},

Your interview is scheduled for today at {interview_time}. Here is your meeting link:

{meeting_link}

Please join 5 minutes before the scheduled time. If you have any issues connecting, reply to this email immediately.

Best regards,
TalentFlow AI Recruitment Team""",
    },
    "offer": {
        "subject": "Offer of Employment — Congratulations!",
        "body": """Dear {candidate_name},

We are thrilled to extend an offer of employment for the {job_title} position at our organization!

After a thorough review process, we are confident that you are the right fit for our team.

Our HR team will reach out shortly with the full offer details including compensation, benefits, and start date.

Please confirm your acceptance by replying to this email within 3 business days.

Congratulations, and we look forward to welcoming you to the team!

Best regards,
TalentFlow AI Recruitment Team""",
    },
    "forward_to_recruiter": {
        "subject": "New Candidate Assigned — {candidate_name}",
        "body": """Dear {recruiter_name},

A new candidate has been forwarded to you for review.

Candidate: {candidate_name}
Department: {department}
Experience: {experience_years} years
Skills: {skills}

{notes}

Please log in to TalentFlow AI to review the profile and schedule an interview.

Best regards,
TalentFlow AI HR Team""",
    },
}


class EmailMCP:

    @staticmethod
    def _build_message(to: str, subject: str, body: str) -> Dict[str, Any]:
        msg = MIMEMultipart("alternative")
        msg["To"] = to
        msg["From"] = settings.GMAIL_SENDER_EMAIL or "noreply@talentflow.ai"
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        return {"raw": raw}

    @staticmethod
    async def send_email(
        to_email: str,
        subject: str,
        body: str,
    ) -> Dict[str, Any]:
        service = _build_gmail_service()
        message = EmailMCP._build_message(to_email, subject, body)

        if not service:
            print(f"[DEV] Would send email to {to_email}: {subject}")
            return {"success": True, "status": "mock_sent", "to": to_email, "subject": subject}

        try:
            result = service.users().messages().send(userId="me", body=message).execute()
            return {"success": True, "message_id": result["id"], "to": to_email}
        except Exception as e:
            return {"error": str(e), "to": to_email}

    @staticmethod
    async def send_template_email(
        template_name: str,
        to_email: str,
        variables: Dict[str, str],
    ) -> Dict[str, Any]:
        template = EMAIL_TEMPLATES.get(template_name)
        if not template:
            return {"error": f"Template '{template_name}' not found"}

        subject = template["subject"].format(**variables)
        body = template["body"].format(**variables)
        return await EmailMCP.send_email(to_email, subject, body)

    @staticmethod
    def get_available_templates() -> Dict[str, Any]:
        return {
            "templates": list(EMAIL_TEMPLATES.keys()),
            "details": {k: {"subject": v["subject"]} for k, v in EMAIL_TEMPLATES.items()},
        }


email_mcp = EmailMCP()
