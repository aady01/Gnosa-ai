from __future__ import annotations

from pathlib import Path

from alembic.config import Config

from alembic import command

API_ROOT = Path(__file__).resolve().parents[2]


def _cfg() -> Config:
    cfg = Config(str(API_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_ROOT / "alembic"))
    return cfg


def test_migrate_down_and_up_again() -> None:
    cfg = _cfg()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


def test_alembic_check_has_no_drift() -> None:
    command.check(_cfg())
