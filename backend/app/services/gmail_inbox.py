"""
Gmail Inbox Service — manual HR review mode.

Flow:
  1. fetch_inbox()   → returns last 20 emails (excluding own + dismissed)
  2. accept_email()  → HR accepts one email → candidate extracted and created
  3. dismiss_email() → HR dismisses → message_id stored so it never reappears
"""
import base64
import io
import re
import html as html_lib
from typing import Optional
from datetime import datetime, timezone

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.candidate import Candidate, CandidateStatus
from app.models.application import Application, ApplicationStatus
from app.models.audit import AuditLog
from app.models.dismissed_email import DismissedEmail
from sqlalchemy import select

try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    HAS_GOOGLE = True
except ImportError:
    HAS_GOOGLE = False


# ── Gmail service ──────────────────────────────────────────────────────────────

def _build_service():
    if not HAS_GOOGLE or not settings.GMAIL_REFRESH_TOKEN:
        return None
    creds = Credentials(
        token=None,
        refresh_token=settings.GMAIL_REFRESH_TOKEN,
        client_id=settings.GMAIL_CLIENT_ID,
        client_secret=settings.GMAIL_CLIENT_SECRET,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=[
            "https://www.googleapis.com/auth/gmail.send",
            "https://www.googleapis.com/auth/gmail.modify",
            "https://www.googleapis.com/auth/gmail.readonly",
        ],
    )
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


# ── MIME helpers ───────────────────────────────────────────────────────────────

def _get_header(headers: dict, name: str, default: str = "") -> str:
    return headers.get(name, default)


def _extract_email_address(sender: str) -> str:
    match = re.search(r"<([^>]+)>", sender)
    return match.group(1).strip().lower() if match else sender.strip().lower()


def _get_display_name(sender: str) -> str:
    """Extract the human-readable display name from a From header for inbox display."""
    match = re.match(r'^"?([^"<]+)"?\s*<', sender.strip())
    if match:
        return match.group(1).strip()
    return _extract_email_address(sender)


def _parse_sender_name(sender: str) -> tuple[str, str]:
    """Parse first/last name for candidate creation only (not inbox display)."""
    match = re.match(r'^"?([^"<]+)"?\s*<', sender.strip())
    if match:
        name = match.group(1).strip()
        parts = name.split()
        first = parts[0].capitalize() if parts else "Unknown"
        last = " ".join(p.capitalize() for p in parts[1:]) if len(parts) > 1 else "Applicant"
        return first, last
    email_local = _extract_email_address(sender).split("@")[0]
    parts = re.split(r"[._\-+]", email_local)
    parts = [p for p in parts if p and not p.isdigit()]
    first = parts[0].capitalize() if parts else "Unknown"
    last = parts[1].capitalize() if len(parts) > 1 else "Applicant"
    return first, last


def _extract_body(payload: dict) -> str:
    """Recursively extract readable text from Gmail MIME payload."""
    mime = payload.get("mimeType", "")
    if mime == "text/plain":
        data = payload.get("body", {}).get("data", "")
        if data:
            return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="ignore")
    if mime == "text/html":
        data = payload.get("body", {}).get("data", "")
        if data:
            raw = base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="ignore")
            return html_lib.unescape(re.sub(r"<[^>]+>", " ", raw))
    for part in payload.get("parts", []):
        text = _extract_body(part)
        if text and text.strip():
            return text
    return ""


def _filename_from_headers(part: dict) -> str:
    for h in part.get("headers", []):
        if h.get("name", "").lower() in ("content-disposition", "content-type"):
            m = re.search(r'(?:filename|name)\*?=["\']?([^"\';\r\n]+)', h["value"], re.IGNORECASE)
            if m:
                return m.group(1).strip().strip("\"'")
    return ""


def _get_attachments_meta(payload: dict) -> list[dict]:
    """Walk MIME tree and return attachment metadata (no content download)."""
    items: list[dict] = []
    DOCUMENT_MIMES = {
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }

    def _walk(part):
        fn   = part.get("filename", "").strip() or _filename_from_headers(part)
        mime = part.get("mimeType", "")
        body = part.get("body", {})
        att_id = body.get("attachmentId", "")

        if not fn and att_id and mime in DOCUMENT_MIMES:
            ext = {"application/pdf": ".pdf", "application/msword": ".doc"}.get(mime, ".docx")
            fn = f"attachment{ext}"

        if fn:
            items.append({
                "filename": fn,
                "mime_type": mime,
                "size_bytes": body.get("size", 0),
            })
        for sub in part.get("parts", []):
            _walk(sub)

    _walk(payload)
    return items


def _fetch_attachment_content(service, msg_id: str, payload: dict) -> tuple[bytes | None, str | None]:
    """Download the first PDF/DOCX attachment found in the message. Returns (data, filename)."""
    RESUME_EXTS = (".pdf", ".docx", ".doc")

    def _walk(part):
        fn   = part.get("filename", "").strip() or _filename_from_headers(part)
        body = part.get("body", {})
        att_id = body.get("attachmentId", "")
        if fn and fn.lower().endswith(RESUME_EXTS) and att_id:
            try:
                att = service.users().messages().attachments().get(
                    userId="me", messageId=msg_id, id=att_id
                ).execute()
                data_b64 = att.get("data", "")
                if data_b64:
                    return base64.urlsafe_b64decode(data_b64 + "=="), fn
            except Exception as e:
                print(f"[Gmail] Attachment fetch error {fn}: {e}")
        for sub in part.get("parts", []):
            result = _walk(sub)
            if result:
                return result
        return None

    return _walk(payload) or (None, None)


def _parse_file(data: bytes, filename: str) -> str:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    try:
        if ext == "pdf":
            import pdfplumber
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                return "\n".join(p.extract_text() or "" for p in pdf.pages).strip()
        if ext in ("docx", "doc"):
            import docx
            doc = docx.Document(io.BytesIO(data))
            return "\n".join(p.text for p in doc.paragraphs).strip()
    except Exception as e:
        print(f"[Gmail] File parse error ({filename}): {e}")
    return ""


# ── DB helpers ─────────────────────────────────────────────────────────────────

async def _get_dismissed_ids() -> set[str]:
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(DismissedEmail.gmail_message_id))).all()
        return {r[0] for r in rows}


async def _get_existing_emails() -> set[str]:
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(Candidate.email))).all()
        return {r[0].lower() for r in rows}


async def _find_matching_job(subject: str, body: str) -> Optional[int]:
    async with AsyncSessionLocal() as db:
        from app.models.job import Job, JobStatus
        jobs = (await db.execute(select(Job).where(Job.status == JobStatus.open))).scalars().all()
        text = (subject + " " + body).lower()
        for job in jobs:
            if job.title.lower() in text or job.department.lower() in text:
                return job.id
    return None


# ── Public API ─────────────────────────────────────────────────────────────────

async def fetch_inbox() -> dict:
    """
    Fetch the last 20 inbox emails and return a formatted preview list.
    Excludes own email and previously dismissed messages.
    No scoring, no automatic decisions — pure display for HR.
    """
    service = _build_service()
    if not service:
        return {"emails": [], "error": "Gmail not connected. Run gmail_auth.py first."}

    try:
        result = service.users().messages().list(
            userId="me",
            q="in:inbox -category:promotions -category:social",
            maxResults=20,
        ).execute()
    except Exception as e:
        return {"emails": [], "error": str(e)}

    messages = result.get("messages", [])
    if not messages:
        return {"emails": [], "message": "Inbox is empty"}

    dismissed   = await _get_dismissed_ids()
    existing    = await _get_existing_emails()
    own_email   = (settings.GMAIL_SENDER_EMAIL or "").lower()

    emails = []
    for ref in messages:
        msg_id = ref["id"]
        if msg_id in dismissed:
            continue
        try:
            msg = service.users().messages().get(
                userId="me", id=msg_id, format="full"
            ).execute()
            headers     = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
            sender_raw  = _get_header(headers, "From")
            subject     = _get_header(headers, "Subject", "(no subject)")
            date_str    = _get_header(headers, "Date", "")
            sender_email = _extract_email_address(sender_raw)

            if sender_email == own_email:
                continue

            body_text    = _extract_body(msg["payload"])
            attachments  = _get_attachments_meta(msg["payload"])

            emails.append({
                "message_id": msg_id,
                "sender_raw": sender_raw,
                "sender_email": sender_email,
                "sender_name": _get_display_name(sender_raw),
                "subject": subject,
                "date": date_str,
                "body_preview": body_text[:400].strip(),
                "body_full": body_text[:8000],
                "attachments": attachments,
                "has_attachments": bool(attachments),
                "already_candidate": sender_email in existing,
            })
        except Exception as e:
            print(f"[Gmail] Error fetching message {msg_id}: {e}")

    return {"emails": emails, "total": len(emails)}


async def accept_email(message_id: str, user_id: int) -> dict:
    """
    HR accepts an email → extract resume → create candidate.
    Returns the new candidate's details.
    """
    service = _build_service()
    if not service:
        return {"error": "Gmail not connected"}

    try:
        msg = service.users().messages().get(
            userId="me", id=message_id, format="full"
        ).execute()
    except Exception as e:
        return {"error": f"Could not fetch email: {e}"}

    headers      = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
    sender_raw   = _get_header(headers, "From")
    subject      = _get_header(headers, "Subject", "")
    sender_email = _extract_email_address(sender_raw)
    first, last  = _parse_sender_name(sender_raw)
    body_text    = _extract_body(msg["payload"])

    # Check duplicate
    async with AsyncSessionLocal() as db:
        existing = (await db.execute(
            select(Candidate).where(Candidate.email == sender_email)
        )).scalar_one_or_none()
        if existing:
            return {
                "error": "duplicate",
                "message": f"A candidate with email {sender_email} already exists.",
                "candidate_id": existing.id,
            }

    # Try to parse the attached file first, fall back to body
    att_data, att_filename = _fetch_attachment_content(service, message_id, msg["payload"])
    resume_text   = ""
    resume_source = "email_body"

    if att_data and att_filename:
        parsed_file = _parse_file(att_data, att_filename)
        if parsed_file:
            resume_text   = parsed_file
            resume_source = att_filename

    if not resume_text:
        resume_text   = body_text.strip()
        resume_source = "email_body"

    if not resume_text:
        return {"error": "No content found in email or attachment to extract candidate from."}

    # Parse resume
    from app.services.resume_parser import parse_resume as _parse_resume
    parsed  = _parse_resume(resume_text, first)
    job_id  = await _find_matching_job(subject, body_text + resume_text)

    async with AsyncSessionLocal() as db:
        # Mark dismissed so it won't appear in inbox again
        db.add(DismissedEmail(gmail_message_id=message_id, dismissed_by=user_id))

        candidate = Candidate(
            first_name=first,
            last_name=last,
            email=sender_email,
            resume_text=resume_text,
            cover_letter=body_text[:3000] if body_text else None,
            status=CandidateStatus.applied,
            source="email",
            skills=parsed["skills"],
            experience_years=parsed["experience_years"],
            education=parsed["education"],
            work_experience=parsed["work_experience"],
            department=parsed["department"],
            ai_summary=parsed["ai_summary"],
            phone=parsed.get("phone"),
            linkedin_url=parsed.get("linkedin_url"),
            github_url=parsed.get("github_url"),
        )
        db.add(candidate)
        await db.flush()

        if job_id:
            db.add(Application(
                candidate_id=candidate.id,
                job_id=job_id,
                status=ApplicationStatus.submitted,
                applied_at=datetime.now(timezone.utc),
            ))

        db.add(AuditLog(
            action="candidate_created_from_email",
            resource_type="candidate",
            resource_id=candidate.id,
            details={
                "sender": sender_raw,
                "subject": subject,
                "resume_source": resume_source,
                "accepted_by": user_id,
            },
        ))
        await db.commit()

        # Background AI summary enrichment
        try:
            from app.agents.summary_agent import summary_agent
            profile = {
                "name": f"{first} {last}",
                "skills": candidate.skills or [],
                "experience_years": candidate.experience_years,
                "work_experience": candidate.work_experience or [],
                "education": candidate.education or [],
                "projects": candidate.projects or [],
                "certifications": candidate.certifications or [],
                "department": candidate.department,
            }
            result = await summary_agent.generate_summary(profile)
            if not result.get("parse_error"):
                candidate.ai_summary = result.get("summary")
                await db.commit()
        except Exception as e:
            print(f"[Gmail] AI summary error: {e}")

        return {
            "success": True,
            "candidate_id": candidate.id,
            "candidate_name": f"{first} {last}",
            "email": sender_email,
            "department": candidate.department,
            "skills": (candidate.skills or [])[:6],
            "experience_years": candidate.experience_years,
            "resume_source": resume_source,
        }


async def dismiss_email(message_id: str, user_id: int) -> dict:
    """Store dismissed message ID so it never reappears in the inbox view."""
    async with AsyncSessionLocal() as db:
        existing = (await db.execute(
            select(DismissedEmail).where(DismissedEmail.gmail_message_id == message_id)
        )).scalar_one_or_none()
        if not existing:
            db.add(DismissedEmail(gmail_message_id=message_id, dismissed_by=user_id))
            await db.commit()
    return {"success": True, "dismissed": message_id}


async def check_gmail_status() -> dict:
    service = _build_service()
    if not service:
        return {"connected": False, "message": "Gmail not configured"}
    try:
        profile = service.users().getProfile(userId="me").execute()
        return {
            "connected": True,
            "sender_email": profile.get("emailAddress"),
            "messages_total": profile.get("messagesTotal"),
        }
    except Exception as e:
        return {"connected": False, "message": str(e)}
