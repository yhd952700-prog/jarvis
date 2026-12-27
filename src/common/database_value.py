"""Database shape judgement sole authority (database-check 2026-12-27).

Residual database surfaces after storage/cache/ttl/backup batches.
Probes before fix: is_sqlite_file crashed on container/None and
treated an int as a file descriptor; open_sqlite_schema crashed on
container path/schema and leaked the connection on bad schema;
ensure_column crashed on case-variant duplicate columns and
accepted empty DDL / garbage identifiers interpolated into SQL;
close crashed on garbage _conn / missing _lock; apply_no_mmap
interpolated synchronous/busy_timeout_ms into PRAGMA f-strings
unjudged (OFF durability downgrade, garbage); connect_no_mmap took
NaN timeout and "false" check_same_thread; db_guard crashed on
container sql/db/base_dir and coerced str/bool/float caps and
NaN/inf timeouts into judge facts.

Shape only: a db path is non-empty text or PathLike (never an int
fd), a schema/identifier/DDL is bounded single-statement text, a
synchronous level is NORMAL/FULL/EXTRA (OFF is a durability
downgrade, refused), busy timeout is a true bounded int, connect
timeout is finite. Garbage never rides into errors.

sqlite-check continuation: connect **kwargs judged (uri="false"
truthy URI parsing, garbage isolation/detect/factory/cached/
autocommit), connection shape judged for journal/tx/ensure.
"""
from __future__ import annotations

import math
import os
import re
from typing import Any, Optional

MAX_BUSY_TIMEOUT_MS = 600_000
MAX_CONNECT_TIMEOUT_S = 3600.0
MAX_SCHEMA_CHARS = 1_000_000
_SYNCHRONOUS_LEVELS = frozenset({"NORMAL", "FULL", "EXTRA"})
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def db_path_or_none(value: Any) -> Optional[str]:
    """Non-empty text/PathLike path; int fd/container reads None."""
    if isinstance(value, os.PathLike):
        value = os.fspath(value)
    if not isinstance(value, str) or not value.strip():
        return None
    if "\x00" in value:
        return None
    return value


def db_path_or_raise(value: Any) -> str:
    path = db_path_or_none(value)
    if path is None:
        raise ValueError("database path must be non-empty text")
    return path


def schema_text_or_raise(value: Any) -> str:
    if not isinstance(value, str) or not value.strip() \
            or len(value) > MAX_SCHEMA_CHARS or "\x00" in value:
        raise ValueError("database schema must be non-empty text")
    return value


def identifier_or_raise(value: Any) -> str:
    """Bare SQL identifier; anything else never reaches interpolation."""
    if not isinstance(value, str) or not _IDENTIFIER_RE.match(value):
        raise ValueError("database identifier is invalid")
    return value


def column_ddl_or_raise(value: Any) -> str:
    """Single column definition: bounded, no statement separator."""
    if not isinstance(value, str) or not value.strip() \
            or len(value) > 1000 or ";" in value or "\x00" in value \
            or "--" in value or "/*" in value:
        raise ValueError("database column definition is invalid")
    return value.strip()


def synchronous_or_raise(value: Any) -> str:
    """NORMAL/FULL/EXTRA only; OFF downgrade and garbage refused."""
    if not isinstance(value, str):
        raise ValueError("synchronous level is invalid")
    level = value.strip().upper()
    if level not in _SYNCHRONOUS_LEVELS:
        raise ValueError("synchronous level is invalid")
    return level


def busy_timeout_ms_or_raise(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0 or value > MAX_BUSY_TIMEOUT_MS:
        raise ValueError("busy timeout is invalid")
    return value


def connect_timeout_or_raise(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("connect timeout is invalid")
    parsed = float(value)
    if not math.isfinite(parsed) or parsed < 0 \
            or parsed > MAX_CONNECT_TIMEOUT_S:
        raise ValueError("connect timeout is invalid")
    return parsed


def true_bool_or_raise(value: Any, label: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{label} must be a boolean")
    return value


_ISOLATION_LEVELS = frozenset({"", "DEFERRED", "IMMEDIATE", "EXCLUSIVE"})
_CONNECT_KWARGS = frozenset({
    "uri", "isolation_level", "detect_types", "factory",
    "cached_statements", "autocommit",
})


def connection_or_raise(value: Any) -> Any:
    """Connection-shaped: execute/commit/rollback all callable."""
    for name in ("execute", "commit", "rollback"):
        if not callable(getattr(value, name, None)):
            raise ValueError("database connection is invalid")
    return value


def execute_connection_or_raise(value: Any) -> Any:
    """PRAGMA-probe-shaped: callable execute only.

    journal_mode/apply_no_mmap never commit or roll back, so requiring
    the full connection shape refused duck-typed probe connections
    that the legacy code accepted; garbage without execute is still
    refused neutrally.
    """
    if not callable(getattr(value, "execute", None)):
        raise ValueError("database connection is invalid")
    return value


def connect_kwargs_or_raise(kwargs: Any) -> dict:
    """sqlite3.connect extra kwargs judged before any sidecar/connect.

    uri="false" is truthy and would enable URI ?mode= parsing;
    garbage isolation/detect/factory/cached/autocommit crashed raw
    inside sqlite3 or coerced (bool cached_statements). Unknown
    kwargs refused neutrally, never echoed.
    """
    if not isinstance(kwargs, dict):
        raise ValueError("database connect options are invalid")
    judged: dict = {}
    for key, value in kwargs.items():
        if key not in _CONNECT_KWARGS:
            raise ValueError("database connect options are invalid")
        if key == "uri":
            judged[key] = true_bool_or_raise(value, "uri")
        elif key == "isolation_level":
            if value is not None and not (
                    isinstance(value, str)
                    and value in _ISOLATION_LEVELS):
                raise ValueError("database connect options are invalid")
            judged[key] = value
        elif key == "detect_types":
            if isinstance(value, bool) or not isinstance(value, int) \
                    or value < 0 or value > 3:
                raise ValueError("database connect options are invalid")
            judged[key] = value
        elif key == "factory":
            if not callable(value):
                raise ValueError("database connect options are invalid")
            judged[key] = value
        elif key == "cached_statements":
            if isinstance(value, bool) or not isinstance(value, int) \
                    or value < 0 or value > 10_000:
                raise ValueError("database connect options are invalid")
            judged[key] = value
        elif key == "autocommit":
            # sqlite3.LEGACY_TRANSACTION_CONTROL == -1 (3.12+).
            if not isinstance(value, bool) and not (
                    isinstance(value, int) and value == -1):
                raise ValueError("database connect options are invalid")
            judged[key] = value
    return judged
