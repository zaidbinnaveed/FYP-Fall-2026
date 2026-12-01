"""Column types that behave the same on PostgreSQL 16 and on SQLite (demo profile).

* ``UTCDateTime``: ``TIMESTAMPTZ`` on PostgreSQL. SQLite has no time zone support, so values are
  converted to UTC and stored naive, and read back as aware UTC datetimes. Naive input is refused.
* ``JSONType``: ``JSONB`` on PostgreSQL, ``JSON`` (text) elsewhere.
* UUID columns use SQLAlchemy's ``Uuid`` (native ``uuid`` on PostgreSQL, ``CHAR(32)`` on SQLite).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

JSONType = JSON().with_variant(JSONB(), "postgresql")


class UTCDateTime(TypeDecorator[datetime]):
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("naive datetimes are not allowed; use app.core.time.utc_now()")
        value = value.astimezone(UTC)
        return value.replace(tzinfo=None) if dialect.name == "sqlite" else value

    def process_result_value(self, value: Any, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if not isinstance(value, datetime):
            raise TypeError(f"unexpected datetime value {value!r}")
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
