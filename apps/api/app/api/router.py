from __future__ import annotations

from fastapi import APIRouter

from app.api import analyses, maps, resumes

router = APIRouter(prefix="/v1")
router.include_router(resumes.router)
router.include_router(analyses.router)
router.include_router(maps.router)
