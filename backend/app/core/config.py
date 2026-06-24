from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    # App
    APP_NAME: str = "TalentFlow AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Database (defaults to SQLite for local dev — override with PostgreSQL URL in .env)
    DATABASE_URL: str = "sqlite+aiosqlite:///./talentflow.db"
    SYNC_DATABASE_URL: str = "sqlite:///./talentflow.db"

    # JWT
    SECRET_KEY: str = "change-this-super-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 8  # 8 hours

    # Gemini / Google ADK
    GOOGLE_API_KEY: str = ""
    GOOGLE_PROJECT_ID: str = ""
    GOOGLE_REGION: str = "us-central1"

    # Gmail API
    GMAIL_CLIENT_ID: str = ""
    GMAIL_CLIENT_SECRET: str = ""
    GMAIL_REFRESH_TOKEN: str = ""
    GMAIL_SENDER_EMAIL: str = ""

    # Google Calendar API
    CALENDAR_CLIENT_ID: str = ""
    CALENDAR_CLIENT_SECRET: str = ""
    CALENDAR_REFRESH_TOKEN: str = ""

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # CORS
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "https://talentflow-ai.vercel.app",
    ]

    # File uploads
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
