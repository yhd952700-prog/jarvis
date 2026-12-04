"""SQLite connections without memory-mapped state (charter decision 2, base).

Root cause (closing/r1/GATEWAY-LOAD-DEATH-DIAGNOSIS.md, 2026-12-02): every
gateway SQLite store ran ``PRAGMA journal_mode=WAL``. WAL mode memory-maps
the ``-shm`` wal-index file; when the disk quota is exhausted (EDQUOT) a
dirty-page writeback fails and the kernel delivers SIGBUS -- the gateway
dies instantly, no traceback, no clean shutdown. WAL *always* mmaps -shm;
there is no pragma that keeps WAL and drops the mapping. The only way to
have zero mmap'd gateway state is to leave WAL mode entirely.

``apply_no_mmap`` puts an already-open connection into the no-mmap shape:
  * ``journal_mode=DELETE`` (rollback journal; no ``-shm``/``-wal`` files
    exist at all), verified by reading the pragma back -- a failed switch
    raises instead of silently staying on WAL;
  * ``mmap_size=0`` (belt and braces: the main database file is never
    memory-mapped either);
  * ``busy_timeout`` (writers serialise on the file lock; readers wait --
    DELETE mode has no WAL-style concurrent readers);
  * ``synchronous=NORMAL`` by default -- the same process-crash guarantee
    WAL+NORMAL gave (power-loss survival is NOT claimed; the audit store
    raises this to FULL through its own durability helper, as before).

Two measured subtleties, both inherited from ``src/workflow/store.py``:
  * a journal-mode switch does NOT honour ``busy_timeout`` -- two processes
    creating the same database at once race with "database is locked". So
    the switch reads the current mode first (already DELETE => no-op) and
    retries a bounded number of times with a short sleep.
  * switching a database OUT of WAL checkpoints the WAL first (SQLite does
    this itself), so no committed data is lost; stale ``-wal``/``-shm``
    files may remain on disk and are harmless -- they are never opened
    again once the header says DELETE.
"""

from __future__ import annotations

import sqlite3
import time

__all__ = ["apply_no_mmap", "connect_no_mmap", "journal_mode"]

_DEFAULT_BUSY_TIMEOUT_MS = 10_000
_SWITCH_ATTEMPTS = 20
_SWITCH_RETRY_DELAY_SEC = 0.1


def journal_mode(conn: sqlite3.Connection) -> str:
    """Return the connection's current journal mode, lower-cased."""
    try:
        row = conn.execute("PRAGMA journal_mode").fetchone()
    except sqlite3.Error:
        return ""
    if not row:
        return ""
    return str(row[0]).lower()


def apply_no_mmap(
    conn: sqlite3.Connection,
    *,
    busy_timeout_ms: int = _DEFAULT_BUSY_TIMEOUT_MS,
    synchronous: str = "NORMAL",
) -> str:
    """Put ``conn`` into the no-mmap shape; return the resulting mode.

    Raises ``RuntimeError`` if the journal mode cannot be moved to DELETE
    (fail loud at open time -- a store that silently stays on WAL keeps
    the SIGBUS hazard), and propagates any other ``sqlite3.Error``.

    ``journal_mode=memory`` is accepted as-is: an in-memory database (or
    an in-RAM journal) has no ``-shm`` file on disk at all, so there is
    nothing to mmap -- switching it to DELETE is a no-op that SQLite
    reports back as ``memory`` anyway.
    """
    if journal_mode(conn) not in ("delete", "memory"):
        last_exc: Exception | None = None
        for _attempt in range(_SWITCH_ATTEMPTS):
            try:
                conn.execute("PRAGMA journal_mode=DELETE")
                last_exc = None
                break
            except sqlite3.OperationalError as exc:
                last_exc = exc
                time.sleep(_SWITCH_RETRY_DELAY_SEC)
        if last_exc is not None:
            raise last_exc
    mode = journal_mode(conn)
    if mode not in ("delete", "memory"):
        raise RuntimeError(
            f"could not move SQLite store off WAL: journal_mode={mode!r} "
            "(want 'delete'; WAL mmaps -shm and dies SIGBUS under quota)"
        )
    conn.execute(f"PRAGMA mmap_size=0")
    conn.execute(f"PRAGMA synchronous={synchronous}")
    conn.execute(f"PRAGMA busy_timeout={busy_timeout_ms}")
    return mode


def connect_no_mmap(
    path: str,
    *,
    timeout: float = 30.0,
    check_same_thread: bool = True,
    busy_timeout_ms: int = _DEFAULT_BUSY_TIMEOUT_MS,
    synchronous: str = "NORMAL",
    **connect_kwargs,
) -> sqlite3.Connection:
    """Open ``path`` with the no-mmap shape applied. See ``apply_no_mmap``."""
    conn = sqlite3.connect(path, timeout=timeout, check_same_thread=check_same_thread, **connect_kwargs)
    try:
        apply_no_mmap(conn, busy_timeout_ms=busy_timeout_ms, synchronous=synchronous)
    except Exception:
        conn.close()
        raise
    return conn
