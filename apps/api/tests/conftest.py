from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncGenerator, Generator
from pathlib import Path

import asyncpg
import pytest
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from alembic import command

API_ROOT = Path(__file__).resolve().parents[1]
ALEMBIC_INI = API_ROOT / "alembic.ini"


def _test_database_url() -> str:
    # Import the settings class without triggering the cached get_settings().
    from app.core.config import Settings

    dev = Settings().database_url
    return make_url(dev).set(database="gnosa_test").render_as_string(hide_password=False)


TEST_DATABASE_URL = _test_database_url()
os.environ["DATABASE_URL"] = TEST_DATABASE_URL


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    for item in items:
        parts = Path(str(item.fspath)).parts
        if "integration" in parts:
            item.add_marker(pytest.mark.integration)
        if "e2e" in parts:
            item.add_marker(pytest.mark.e2e)


async def _create_test_database() -> None:
    url = make_url(TEST_DATABASE_URL)
    admin = url.set(database="postgres")
    conn = await asyncpg.connect(
        host=admin.host,
        port=admin.port or 5432,
        user=admin.username,
        password=admin.password,
        database=admin.database,
    )
    try:
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", url.database)
        if not exists:
            await conn.execute(f'CREATE DATABASE "{url.database}"')
    finally:
        await conn.close()


@pytest.fixture(scope="session", autouse=True)
def _database(request: pytest.FixtureRequest) -> Generator[None]:
    needs_db = any(
        item.get_closest_marker("integration") or item.get_closest_marker("e2e")
        for item in request.session.items
    )
    if not needs_db:
        yield
        return
    asyncio.run(_create_test_database())
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(API_ROOT / "alembic"))
    command.upgrade(cfg, "head")
    yield


async def _truncate_all() -> None:
    from app.db.base import Base
    from app.db.session import dispose_engine, get_engine

    names = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    async with get_engine().begin() as conn:
        await conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    await dispose_engine()


@pytest.fixture(autouse=True)
async def _clean_integration(request: pytest.FixtureRequest) -> AsyncGenerator[None]:
    yield
    if request.node.get_closest_marker("integration") or request.node.get_closest_marker("e2e"):
        await _truncate_all()


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:
    from app.db.session import get_sessionmaker

    async with get_sessionmaker()() as session:
        yield session
