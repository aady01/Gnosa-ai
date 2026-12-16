from __future__ import annotations

import asyncio

import redis.asyncio as aioredis
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.db.session import get_engine

router = APIRouter()


async def _check_db() -> bool:
    try:
        from sqlalchemy import text

        async with get_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _check_redis() -> bool:
    # redis.asyncio.from_url is untyped in the published stubs
    client = aioredis.from_url(get_settings().redis_url)  # type: ignore[no-untyped-call]
    try:
        return bool(await asyncio.wait_for(client.ping(), timeout=3))
    except Exception:
        return False
    finally:
        await client.aclose()


@router.get("/health")
async def health() -> JSONResponse:
    db, redis_ok = await asyncio.gather(_check_db(), _check_redis())
    ok = db and redis_ok
    body = {"status": "ok" if ok else "error", "db": db, "redis": redis_ok}
    return JSONResponse(status_code=200 if ok else 503, content=body)
