from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, Text
from app.core.database import Base


class EmailTrace(Base):
    __tablename__ = "email_traces"

    id = Column(Integer, primary_key=True, index=True)
    gmail_message_id = Column(String, index=True, unique=True)

    # ── Sender info ────────────────────────────────────────────────────────
    sender_raw = Column(String)        # full "Name <email>" header value
    sender_email = Column(String)
    sender_name = Column(String)

    # ── Email content ──────────────────────────────────────────────────────
    subject = Column(String)
    body_preview = Column(String)      # first 300 chars (for display)
    body_full = Column(Text)           # full body (needed to create candidate on manual approval)

    # ── Sender filter result ───────────────────────────────────────────────
    sender_blocked = Column(Boolean, default=False)
    block_reason = Column(String, nullable=True)   # "pattern:noreply" | "domain:suno.com"

    # ── Attachment metadata ────────────────────────────────────────────────
    # [{name, mime_type, size_bytes, is_resume_type, content_downloaded}]
    attachments_info = Column(JSON, default=list)

    # ── Scoring ────────────────────────────────────────────────────────────
    score = Column(Integer, default=0)
    # ["+3 PDF attachment (resume.pdf)", "+5 dear hiring manager", ...]
    signals = Column(JSON, default=list)

    # ── Decision ───────────────────────────────────────────────────────────
    # "auto_accept" | "manual_review" | "rejected" | "junk" |
    # "own_email" | "already_imported" | "no_content" | "error"
    decision = Column(String)
    skip_reason = Column(String, nullable=True)   # human-readable reason for non-accept

    # If auto-accepted → candidate created
    candidate_id = Column(Integer, nullable=True)

    # ── Manual review queue ────────────────────────────────────────────────
    # "pending" → HR hasn't acted yet
    # "approved" → HR approved, candidate created
    # "dismissed" → HR dismissed
    review_status = Column(String, nullable=True)  # only set when decision=manual_review
    review_decision = Column(String, nullable=True)
    review_notes = Column(String, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    # ── ML data collection ─────────────────────────────────────────────────
    # Stores ground truth for future classifier training
    human_label = Column(String, nullable=True)   # "resume" | "not_resume"

    checked_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
