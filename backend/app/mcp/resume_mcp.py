"""
Resume MCP Server — handles resume storage, retrieval, and parsing triggers.
"""
import os
import io
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.resume import Resume
from app.core.database import AsyncSessionLocal
from app.core.config import settings

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


class ResumeMCP:

    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        if not HAS_PDFPLUMBER:
            return ""
        try:
            with pdfplumber.open(file_path) as pdf:
                return "\n".join(page.extract_text() or "" for page in pdf.pages)
        except Exception:
            return ""

    @staticmethod
    def extract_text_from_docx(file_path: str) -> str:
        if not HAS_DOCX:
            return ""
        try:
            doc = Document(file_path)
            return "\n".join(para.text for para in doc.paragraphs)
        except Exception:
            return ""

    @staticmethod
    def extract_text(file_path: str, file_type: str) -> str:
        if file_type in ("application/pdf", "pdf"):
            return ResumeMCP.extract_text_from_pdf(file_path)
        elif file_type in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
        ):
            return ResumeMCP.extract_text_from_docx(file_path)
        # Plain text fallback
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception:
            return ""

    @staticmethod
    async def store_resume(
        candidate_id: int,
        filename: str,
        file_path: str,
        file_type: str,
        file_size_bytes: Optional[int] = None,
    ) -> Dict[str, Any]:
        raw_text = ResumeMCP.extract_text(file_path, file_type)
        async with AsyncSessionLocal() as db:
            # Mark previous resumes as not current
            result = await db.execute(
                select(Resume).where(
                    Resume.candidate_id == candidate_id,
                    Resume.is_current == True,
                )
            )
            old_resumes = result.scalars().all()
            version = 1
            for r in old_resumes:
                r.is_current = False
                version = max(version, r.version + 1)

            resume = Resume(
                candidate_id=candidate_id,
                filename=filename,
                file_path=file_path,
                file_type=file_type,
                file_size_bytes=file_size_bytes,
                raw_text=raw_text,
                is_current=True,
                version=version,
            )
            db.add(resume)
            await db.commit()
            await db.refresh(resume)
            return {"resume_id": resume.id, "raw_text_length": len(raw_text), "version": version}

    @staticmethod
    async def get_resume(resume_id: int) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Resume).where(Resume.id == resume_id))
            resume = result.scalar_one_or_none()
            if not resume:
                return {"error": f"Resume {resume_id} not found"}
            return {
                "id": resume.id,
                "candidate_id": resume.candidate_id,
                "filename": resume.filename,
                "file_path": resume.file_path,
                "raw_text": resume.raw_text,
                "parsed_data": resume.parsed_data,
                "version": resume.version,
                "is_current": resume.is_current,
            }

    @staticmethod
    async def get_current_resume(candidate_id: int) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Resume).where(
                    Resume.candidate_id == candidate_id,
                    Resume.is_current == True,
                )
            )
            resume = result.scalar_one_or_none()
            if not resume:
                return {"error": f"No current resume found for candidate {candidate_id}"}
            return {
                "id": resume.id,
                "candidate_id": resume.candidate_id,
                "filename": resume.filename,
                "raw_text": resume.raw_text,
                "parsed_data": resume.parsed_data,
            }

    @staticmethod
    async def save_parsed_data(resume_id: int, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Resume).where(Resume.id == resume_id))
            resume = result.scalar_one_or_none()
            if not resume:
                return {"error": f"Resume {resume_id} not found"}
            resume.parsed_data = parsed_data
            await db.commit()
            return {"success": True, "resume_id": resume_id}


resume_mcp = ResumeMCP()
