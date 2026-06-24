import asyncio
import sys
sys.path.insert(0, ".")

async def debug():
    from app.services.gmail_inbox import _build_service, _extract_email_body, _extract_attachments, _is_application_email, APPLICATION_KEYWORDS
    from app.core.database import AsyncSessionLocal
    from app.models.candidate import Candidate
    from app.core.config import settings
    from sqlalchemy import select

    service = _build_service()
    results = service.users().messages().list(userId="me", q="in:inbox", maxResults=10).execute()
    messages = results.get("messages", [])
    print(f"Found {len(messages)} messages in inbox")

    async with AsyncSessionLocal() as db:
        existing = set(r[0] for r in (await db.execute(select(Candidate.email))).all())
    print(f"Existing candidate emails: {existing}\n")

    for ref in messages[:8]:
        msg = service.users().messages().get(userId="me", messageId=ref["id"], format="full").execute()
        headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
        sender = headers.get("From", "")
        subject = headers.get("Subject", "No Subject")
        body = _extract_email_body(msg["payload"])
        attachments = _extract_attachments(service, ref["id"], msg["payload"])
        has_attach = any(a["filename"].lower().endswith((".pdf", ".docx", ".doc")) for a in attachments)
        is_app = _is_application_email(subject, body) or has_attach

        import re
        def get_email(s):
            m = re.search(r"<([^>]+)>", s)
            return m.group(1) if m else s.strip()

        email_addr = get_email(sender)
        already_exists = email_addr in existing
        is_own = email_addr == settings.GMAIL_SENDER_EMAIL

        filenames = [a["filename"] for a in attachments]

        print(f"From:    {sender[:70]}")
        print(f"Subject: {subject[:70]}")
        print(f"Files:   {filenames}")
        print(f"HasResume: {has_attach} | IsApp: {is_app} | AlreadyExists: {already_exists} | IsOwn: {is_own}")

        if not is_app:
            text = (subject + " " + body).lower()
            matches = [kw for kw in APPLICATION_KEYWORDS if kw in text]
            print(f"Keywords matched: {matches}")
            print(f"Body preview: {body[:200]!r}")
        print()

asyncio.run(debug())
