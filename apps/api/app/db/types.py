from __future__ import annotations

from enum import StrEnum

from sqlalchemy import Enum as SAEnum


def enum_type[E: StrEnum](enum_cls: type[E], name: str) -> SAEnum:
    """VARCHAR-backed enum with a CHECK constraint (never a native PG enum)."""
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda e: [member.value for member in e],
    )
