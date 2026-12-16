from __future__ import annotations

import logging
from typing import Any

from arq.connections import RedisSettings

from app.core.config import get_settings
from app.db.session import dispose_engine
from app.worker.tasks import run_analysis, runtime_from_settings

logger = logging.getLogger(__name__)


async def on_startup(ctx: dict[str, Any]) -> None:
    ctx.update(runtime_from_settings())


async def on_shutdown(ctx: dict[str, Any]) -> None:
    redis = ctx.get("redis")
    if redis is not None:
        await redis.aclose()
    await dispose_engine()


class WorkerSettings:
    functions = [run_analysis]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    max_jobs = 4
    job_timeout = 1800
    max_tries = 1
    on_startup = on_startup
    on_shutdown = on_shutdown
