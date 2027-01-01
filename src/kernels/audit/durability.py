"""WAL correctness + transaction-consistent snapshot for the audit store
(Q3.5 / R8 / R11).

``configure_audit_durability`` upgrades the evidence store to ``synchronous=FULL``
so a commit survives power loss (the current ``synchronous=NORMAL`` default in
``src/kernels/audit/__init__.py`` only survives process crash).

``snapshot_audit_db`` copies a DB with ``VACUUM INTO`` — a transaction-consistent
copy. This is the correct way to capture the live DB for migration/forensics;
a naive file ``cp`` of a WAL-mode database with an uncheckpointed ``-wal`` loses
data (the R11 hazard).

These helpers operate on a CALLER-SUPPLIED path. They never touch the forensic
snapshot or any Evidence file; a caller must point them only at an
authorised source (e.g. a copy) under the migration run. Tests use synthetic DBs.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Tuple

from src.common import audit_value as _av
from src.common.sqlite_connection import (
    connect_sqlite,
    connect_sqlite_backup_target,
    connect_sqlite_readonly,
)

_VALID_LEVELS = ("OFF", "NORMAL", "FULL", "EXTRA")
# PRAGMA synchronous returns an integer code (0=OFF,1=NORMAL,2=FULL,3=EXTRA);
# normalise back to the human-readable name so callers get a stable string.
_SYNC_INT_TO_NAME = {0: "OFF", 1: "NORMAL", 2: "FULL", 3: "EXTRA"}


def configure_audit_durability(conn: sqlite3.Connection, level: str = "FULL") -> str:
    """Set ``PRAGMA synchronous`` on a connection. Returns the resulting level.

    Use ``FULL`` (or ``EXTRA``) for the evidence-grade audit store so commits
    are fsync'd and survive power loss.
    """
    judged = _av.sync_level_or_none(level)
    if judged is None:
        raise ValueError(
            f"invalid synchronous level; want one of {_VALID_LEVELS}")
    level = judged
    conn.execute(f"PRAGMA synchronous={level}")
    row = conn.execute("PRAGMA synchronous").fetchone()
    if row is None:
        return level
    val = row[0]
    if isinstance(val, int):
        return _SYNC_INT_TO_NAME.get(val, str(val))
    return val


def _count_audit_events(path: str) -> int:
    judged = _av.db_path_or_none(path)
    if judged is None or not os.path.isfile(judged):
        raise ValueError("invalid audit db path shape")
    conn = connect_sqlite_readonly(judged)
    try:
        row = conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()
        return row[0] if row else 0
    finally:
        conn.close()


def _remove_partial(dst_path: str) -> None:
    for suffix in ("", "-wal", "-shm", "-journal"):
        try:
            os.remove(dst_path + suffix)
        except OSError:
            pass


def _backup_api_snapshot(src_path: str, dst_path: str,
                         timeout: int) -> None:
    """Readonly-source snapshot via the SQLite online backup API.

    Same transaction-consistency guarantee as VACUUM INTO (includes
    committed WAL frames); used when VACUUM INTO on a mode=ro source
    refuses with "attempt to write a readonly database" (seen in
    backup-restore-e2e routes-diff, runs 53184776043..53190420218:
    CLI encrypted backup produced no archive at all). The source is
    never opened as a writer here.
    """
    _remove_partial(dst_path)
    src = connect_sqlite_readonly(src_path, query_only=False)
    try:
        src.execute(f"PRAGMA busy_timeout={timeout}")
        dst = connect_sqlite_backup_target(dst_path)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    check = connect_sqlite_readonly(dst_path, immutable=True)
    try:
        row = check.execute("PRAGMA integrity_check").fetchone()
        if not row or row[0] != "ok":
            raise sqlite3.DatabaseError(
                f"backup-api snapshot integrity_check: {row}")
    finally:
        check.close()


def vacuum_into(
    src_path: str,
    dst_path: str,
    *,
    busy_timeout_ms: int = 5000,
    allow_writer_fallback: bool = False,
) -> None:
    """Copy ``src_path`` to ``dst_path`` as a transaction-consistent snapshot.

    Uses ``VACUUM INTO`` (SQLite >= 3.27). ``dst_path`` must not already exist.

    This is the ONE snapshot primitive in the tree: the audit-specific
    :func:`snapshot_audit_db` wraps it, and the backup manager calls it
    directly for any SQLite file it backs up. Deliberately NOT a file copy --
    a plain ``cp`` of a WAL-mode database with an uncheckpointed ``-wal``
    loses committed data (the R11 hazard), and a ``cp``-ed ``-wal`` replayed
    against a different main file corrupts it.
    """
    src_text = _av.db_path_or_none(src_path)
    dst_text = _av.db_path_or_none(dst_path)
    timeout = _av.busy_timeout_or_none(busy_timeout_ms)
    if src_text is None or dst_text is None or timeout is None:
        raise ValueError("invalid snapshot path or busy_timeout shape")
    src_path, dst_path = src_text, dst_text
    if not os.path.isfile(src_path):
        # 缺失源绝不让 sqlite connect 凭空建空库再快照出假成功。
        raise FileNotFoundError("snapshot source does not exist")
    if os.path.exists(dst_path):
        raise FileExistsError(
            f"snapshot destination already exists: {dst_path} "
            f"(VACUUM INTO requires a non-existent target)"
        )
    # query_only would block VACUUM INTO writing the destination;
    # source itself stays mode=ro.
    src = connect_sqlite_readonly(src_path, query_only=False)
    try:
        src.execute(f"PRAGMA busy_timeout={timeout}")
        # NOTE: VACUUM INTO cannot run inside an explicit transaction
        # ("cannot VACUUM from within a transaction"). It is itself a
        # transaction-consistent copy of the source as of the command start, so
        # no surrounding BEGIN is needed — and any concurrent commits on the
        # source simply are not included in the snapshot (correct, since the
        # migration path snapshots only under a single-writer fence / on a copy).
        # Bound parameter, not string interpolation: a destination path
        # containing a quote must snapshot correctly, not break the SQL.
        src.execute("VACUUM INTO ?", (dst_path,))
        return
    except sqlite3.OperationalError as vacuum_error:
        if "readonly" not in str(vacuum_error).lower():
            raise
        first_error = vacuum_error
    finally:
        src.close()
    # VACUUM INTO refused on the readonly source. Fall back to the
    # online backup API (still readonly source, same consistency),
    # then -- only where the caller owns the source data directory
    # (backup faces, never forensic/audit snapshots) -- to a writer
    # connection through the sole entry, which can perform WAL
    # recovery a mode=ro connection cannot.
    try:
        _backup_api_snapshot(src_path, dst_path, timeout)
        return
    except Exception as backup_error:  # noqa: BLE001 - re-raised below
        if not allow_writer_fallback:
            _remove_partial(dst_path)
            raise sqlite3.OperationalError(
                f"snapshot failed for {src_path}: VACUUM INTO "
                f"readonly ({first_error}); backup API ({backup_error})"
            ) from backup_error
        last_error = backup_error
    _remove_partial(dst_path)
    writer = connect_sqlite(src_path)
    try:
        writer.execute(f"PRAGMA busy_timeout={timeout}")
        writer.execute("VACUUM INTO ?", (dst_path,))
    except Exception as writer_error:  # noqa: BLE001
        _remove_partial(dst_path)
        raise sqlite3.OperationalError(
            f"snapshot failed for {src_path}: VACUUM INTO readonly "
            f"({first_error}); backup API ({last_error}); writer "
            f"VACUUM INTO ({writer_error})") from writer_error
    finally:
        writer.close()


def snapshot_audit_db(
    src_path: str,
    dst_path: str,
    *,
    busy_timeout_ms: int = 5000,
) -> Tuple[int, int]:
    """Copy ``src_path`` to ``dst_path`` as a transaction-consistent snapshot.

    Returns ``(source_event_count, dest_event_count)`` for verification.
    """
    vacuum_into(src_path, dst_path, busy_timeout_ms=busy_timeout_ms)

    src_n = _count_audit_events(src_path)
    dst_n = _count_audit_events(dst_path)
    return src_n, dst_n
