from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.deps import get_current_user, get_db_session
from app.core.errors import AppError
from app.db.models.resume import Resume
from app.db.models.user import User
from app.providers.storage.factory import get_storage
from app.schemas.api import ResumeOut
from app.services.resume_parser import UnparseableResumeError, parse

router = APIRouter(prefix="/resumes", tags=["resumes"])

MAX_BYTES = 5 * 1024 * 1024
_CONTENT_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _extension(filename: str) -> str:
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in _CONTENT_TYPES:
        raise AppError("unsupported_file_type", "Only PDF and DOCX resumes are supported.", 415)
    return ext


def _check_magic(ext: str, data: bytes) -> None:
    if ext == "pdf" and not data.startswith(b"%PDF-"):
        raise AppError("unsupported_file_type", "The file is not a valid PDF.", 415)
    if ext == "docx" and not data.startswith(b"PK"):
        raise AppError("unsupported_file_type", "The file is not a valid DOCX.", 415)


@router.post("", status_code=201, response_model=ResumeOut)
async def upload_resume(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> ResumeOut:
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise AppError("file_too_large", "The resume must be 5 MB or smaller.", 413)
    filename = file.filename or "resume"
    ext = _extension(filename)
    _check_magic(ext, data)
    try:
        text = parse(filename, data)
    except UnparseableResumeError as exc:
        raise AppError("unparseable_resume", str(exc), 422) from exc

    resume_id = uuid.uuid4()
    key = f"resumes/{user.id}/{resume_id}.{ext}"
    storage = get_storage(get_settings())
    await storage.put(key, data, _CONTENT_TYPES[ext])
    resume = Resume(
        id=resume_id,
        user_id=user.id,
        filename=filename,
        content_type=_CONTENT_TYPES[ext],
        storage_key=key,
        raw_text=text,
    )
    session.add(resume)
    await session.commit()
    await session.refresh(resume)
    return ResumeOut(id=resume.id, filename=resume.filename, created_at=resume.created_at)


@router.delete("/{resume_id}", status_code=204)
async def delete_resume(
    resume_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> Response:
    resume = await session.scalar(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id)
    )
    if resume is None:
        raise AppError("not_found", "Resume not found.", 404)
    storage = get_storage(get_settings())
    try:
        await storage.delete(resume.storage_key)
    except FileNotFoundError:
        pass
    await session.delete(resume)
    await session.commit()
    return Response(status_code=204)
