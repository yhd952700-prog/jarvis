"""SQLite 连接纪律单权威（路线H下游，2026-12-31）。

此前 81 文件裸连接、FK pragma 仅 6 文件、
busy_timeout 仅 27 文件，纪律靠各 store 自觉。本模块是新连接的
唯一入口：复用既有 ``connect_no_mmap``（journal DELETE/mmap 0/
busy_timeout/synchronous 判定不重造），在此之上统一
``foreign_keys=ON`` 并读回校验，失败关连接大声报错不静默降级。
存量裸连接由 tests/test_h_connection_discipline.py 普查棘轮锁定，
只许减少不许新增，逐批迁入本入口。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any
from urllib.request import pathname2url

from src.common.database_value import busy_timeout_ms_or_raise
from src.common.sqlite_no_mmap import connect_no_mmap

__all__ = ["connect_sqlite", "connect_sqlite_backup_target",
           "connect_sqlite_readonly", "sqlalchemy_sqlite_engine_kwargs"]


def connect_sqlite(path: str, *, row_factory: bool = False,
                   **kwargs: Any) -> sqlite3.Connection:
    """Open a disciplined SQLite connection (no-mmap + FK on)."""
    conn = connect_no_mmap(path, **kwargs)
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        row = conn.execute("PRAGMA foreign_keys").fetchone()
        if not row or int(row[0]) != 1:
            raise RuntimeError("foreign_keys pragma did not take effect")
    except BaseException:
        conn.close()
        raise
    if row_factory:
        conn.row_factory = sqlite3.Row
    return conn


def connect_sqlite_readonly(
        path: str | Path, *, timeout: float = 5.0,
        immutable: bool = False, row_factory: bool = False,
        query_only: bool = True,
        check_same_thread: bool = True,
        busy_timeout_ms: int = 10000) -> sqlite3.Connection:
    """Open an existing SQLite DB read-only (mode=ro probe entry).

    Design: docs/H-READONLY-PROBE-DESIGN-20261231.md. Never creates a
    missing DB, never touches journal_mode/mmap/synchronous (file-level
    write semantics); only connection-level pragmas. ``immutable`` is
    for caller-guaranteed-static files (backup snapshot checks) only.
    ``query_only=False`` exists solely for VACUUM INTO snapshot sources:
    the source stays mode=ro, but query_only would block writing the
    destination file (verified: OperationalError).
    ``busy_timeout_ms`` defaults to the house 10s; callers whose
    pre-migration connect timeout was longer (audit snapshot, 30s)
    pass it explicitly so lock patience never silently shrinks.
    """
    busy_timeout_ms = busy_timeout_ms_or_raise(busy_timeout_ms)
    uri = "file:" + pathname2url(str(Path(path).expanduser())) + "?mode=ro"
    if immutable:
        uri += "&immutable=1"
    conn = sqlite3.connect(uri, uri=True, timeout=timeout,
                           check_same_thread=check_same_thread)
    try:
        if query_only:
            conn.execute("PRAGMA query_only=ON")
            row = conn.execute("PRAGMA query_only").fetchone()
            if not row or int(row[0]) != 1:
                raise RuntimeError("query_only pragma did not take effect")
        conn.execute(f"PRAGMA busy_timeout={busy_timeout_ms}")
        conn.execute("PRAGMA foreign_keys=ON")
        row = conn.execute("PRAGMA foreign_keys").fetchone()
        if not row or int(row[0]) != 1:
            raise RuntimeError("foreign_keys pragma did not take effect")
    except BaseException:
        conn.close()
        raise
    if row_factory:
        conn.row_factory = sqlite3.Row
    return conn


def connect_sqlite_backup_target(
        path: str | Path, *, timeout: float = 5.0,
        busy_timeout_ms: int = 10000,
        isolation_level: str | None = "") -> sqlite3.Connection:
    """Open a ``Connection.backup()`` destination (restore target).

    Deliberately does NOT switch journal_mode: the destination may be
    a live WAL database held open by the running service (upgrade
    rollback), where a journal switch fails "database is locked"
    (verified) and the backup API overwrites content -- including the
    journal mode -- from the source anyway. Only connection-level
    discipline: busy_timeout + mmap_size=0, read back loud on failure.
    """
    busy_timeout_ms = busy_timeout_ms_or_raise(busy_timeout_ms)
    conn = sqlite3.connect(str(path), timeout=timeout,
                           isolation_level=isolation_level)
    try:
        conn.execute(f"PRAGMA busy_timeout={busy_timeout_ms}")
        conn.execute("PRAGMA mmap_size=0")
        row = conn.execute("PRAGMA busy_timeout").fetchone()
        if not row or int(row[0]) != busy_timeout_ms:
            raise RuntimeError("busy_timeout pragma did not take effect")
    except BaseException:
        conn.close()
        raise
    return conn


def sqlalchemy_sqlite_engine_kwargs(url: str) -> dict[str, Any]:
    """Engine kwargs making SQLAlchemy use the single connection entry.

    Choose-one ruling (H, database-81273415): local SQLite connections
    have exactly one authority -- this module (no-mmap/FK/busy_timeout
    discipline). SQLAlchemy stays the ORM/migration/PostgreSQL layer,
    never a second connection authority bypassing that discipline on
    the same file. For ``sqlite://`` URLs return a ``creator`` that
    opens through :func:`connect_sqlite`; other dialects return ``{}``
    (PostgreSQL keeps SQLAlchemy's own driver path).
    """
    raw = (url or "").strip()
    if not raw.lower().startswith("sqlite"):
        return {}
    rest = raw.split(":", 1)[1]
    if rest.startswith("///"):
        path = rest[3:] or ":memory:"
    elif rest in ("", "//", "://"):
        path = ":memory:"
    else:
        raise ValueError(f"unsupported sqlite URL shape: {raw!r}")
    if path.startswith("file:"):
        raise ValueError(
            "sqlite URI URLs bypass the single connection entry; "
            f"pass a plain path URL instead: {raw!r}")

    def _creator() -> sqlite3.Connection:
        return connect_sqlite(path, check_same_thread=False)

    return {"creator": _creator}
