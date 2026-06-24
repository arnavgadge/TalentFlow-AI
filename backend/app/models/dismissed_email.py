from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime
from app.core.database import Base


class DismissedEmail(Base):
    __tablename__ = "dismissed_emails"

    id = Column(Integer, primary_key=True, index=True)
    gmail_message_id = Column(String, unique=True, index=True, nullable=False)
    dismissed_by = Column(Integer, nullable=True)   # user_id
    dismissed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
