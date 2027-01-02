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

Dual-engine 245A moved the judgement bundle to the TS sole authority
``sidecar/src/sqlite-no-mmap-judgement.ts`` (IPC ``sqlite.no_mmap``,
global_legacy envelope, Paperclip MIT validator judgement form,
upstream not copied, enterprise/ee untouched): journal-mode readback
normalisation and sqlite-error swallowing, delete/memory acceptance,
the bounded OperationalError switch retry, the post-switch
RuntimeError gate, the pragma sequence and the connect-failure close
gate, in old short-circuit order. The former Python judgement was
deleted; this module is a thin adapter probing staged in the old
order (journal_probe/journal_row/initial/switch_attempt/final/
connect/apply_outcome) and extracting typed facts only
(equality/truthiness/exception-class booleans, switch attempt count,
probe error sources). Mode text, exception text/reprs, the database
path and pragma arguments never cross IPC and are refilled locally;
sqlite3 execution stays Python probe work. Core unavailable fails
closed -- no no-mmap verdict is fabricated locally.
"""

from __future__ import annotations

import sqlite3
import time
from typing import Any

from src.common.database_value import (
    busy_timeout_ms_or_raise,
    connect_kwargs_or_raise,
    execute_connection_or_raise,
    connect_timeout_or_raise,
    db_path_or_raise,
    synchronous_or_raise,
    true_bool_or_raise,
)

__all__ = ["apply_no_mmap", "connect_no_mmap", "journal_mode"]

_DEFAULT_BUSY_TIMEOUT_MS = 10_000


# Deterministic-verdict memo (database-a05b79bc5eea): every
# connect_sqlite re-ran the staged pragma judgement over IPC
# (journal probe/row/initial/final/connect/apply phases), and
# per-thread revocation read connections connect on the auth
# path of every history read -- the 20-concurrent mount paid
# dozens of identical IPCs for a finite boolean/enum fact
# space. The verdict is a pure function of the exact params;
# memoise by (client identity, frozen params), resolving the
# client first so core-unavailable still fails closed, never
# cache failures, hold the client ref so its id cannot be
# reused, and copy verdicts in/out. A cached "raise" verdict
# still raises this call's captured error below. Bounded.
_VERDICT_CACHE: dict = {}
_VERDICT_CACHE_MAX = 256


def _freeze_params(params: dict[str, Any]):
    frozen = []
    for key, item in params.items():
        if type(key) is not str:
            return None
        if item is not None and type(item) not in (str, int, bool):
            return None
        frozen.append((key, item))
    return tuple(sorted(frozen))


def _copy_verdict(verdict: dict[str, Any]):
    copied = {}
    for key, item in verdict.items():
        if type(item) is list:
            if not all(type(entry) is str for entry in item):
                return None
            copied[key] = list(item)
        elif item is None or type(item) in (str, int, bool):
            copied[key] = item
        else:
            return None
    return copied


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.sqlite_no_mmap_judgement import (
        GLOBAL_SPACE,
        default_client,
        judge,
    )

    client = default_client()
    frozen = _freeze_params(params)
    cache_key = None
    verdict = None
    if frozen is not None:
        cache_key = (id(client), frozen)
        entry = _VERDICT_CACHE.get(cache_key)
        if entry is not None:
            verdict = _copy_verdict(entry[1])
    if verdict is None:
        verdict = judge("sqlite_no_mmap", GLOBAL_SPACE, params)
        if cache_key is not None and type(verdict) is dict:
            copied = _copy_verdict(verdict)
            if copied is not None:
                if len(_VERDICT_CACHE) >= _VERDICT_CACHE_MAX:
                    _VERDICT_CACHE.clear()
                _VERDICT_CACHE[cache_key] = (client, copied)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"sqlite_no_mmap probe {source} failed "
            "without a captured error")
    return verdict


def _unexpected(phase: str, verdict: dict[str, Any]) -> TypeError:
    return TypeError(
        f"sqlite_no_mmap {phase} verdict unexpected: "
        f"{verdict.get('action')!r}")


def journal_mode(conn: sqlite3.Connection) -> str:
    """Return the connection's current journal mode, lower-cased."""
    # sqlite-check: garbage conn judged before sidecar, not raw crash.
    execute_connection_or_raise(conn)
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "journal_probe",
        "is_sqlite_error": False,
        "error_source": None,
    }
    row: Any = None
    try:
        row = conn.execute("PRAGMA journal_mode").fetchone()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["probe"] = exc
        params["is_sqlite_error"] = isinstance(exc, sqlite3.Error)
        params["error_source"] = "probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "empty":
        return ""
    if action != "continue":
        raise _unexpected("journal_probe", verdict)

    errors = {}
    params = {
        "phase": "journal_row",
        "row_truthy": False,
        "error_source": None,
    }
    lowered: Any = None
    try:
        params["row_truthy"] = bool(row)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["bool_probe"] = exc
        params["error_source"] = "bool_probe"
    else:
        if params["row_truthy"]:
            try:
                lowered = str(row[0]).lower()
            except BaseException as exc:  # noqa: BLE001
                errors["value_probe"] = exc
                params["error_source"] = "value_probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "empty":
        return ""
    if action == "value":
        return lowered
    raise _unexpected("journal_row", verdict)


def _membership_facts(
    phase: str, mode: Any,
) -> tuple[dict[str, Any], dict[str, BaseException]]:
    """Legacy ``mode in ("delete", "memory")`` equality probes,
    in tuple order with the same short-circuit."""
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": phase,
        "eq_delete": False,
        "eq_memory": False,
        "error_source": None,
    }
    try:
        params["eq_delete"] = bool("delete" == mode)  # noqa: SIM300 - legacy tuple membership eq direction
        if not params["eq_delete"]:
            params["eq_memory"] = bool("memory" == mode)  # noqa: SIM300 - legacy tuple membership eq direction
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["probe"] = exc
        params["error_source"] = "probe"
    return params, errors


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
    # database-check: PRAGMA 拼接值先判定（OFF 降级/垃圾拒绝），
    # 不等 sidecar 判定后才进 f-string。
    synchronous = synchronous_or_raise(synchronous)
    busy_timeout_ms = busy_timeout_ms_or_raise(busy_timeout_ms)
    if not callable(getattr(conn, "execute", None)):
        raise ValueError("database connection is invalid")
    # Bounded lock failure (I/J v14, measured): the journal
    # probe/switch DOES wait on the connection busy handler,
    # so a ledger under an exclusive lock multiplied the
    # connect timeout (10-30s) by the 20 switch attempts --
    # approval decide hung >120s with no bound. Zero the
    # busy timeout for probe/switch so each attempt fails
    # fast and the judged 20x100ms retry is the whole bound
    # (~2s); the final pragma sequence restores
    # busy_timeout_ms for real queries.
    conn.execute("PRAGMA busy_timeout=0")
    params, errors = _membership_facts("initial", journal_mode(conn))
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "switch":
        attempt = 0
        while True:
            errors = {}
            params = {
                "phase": "switch_attempt",
                "attempt": attempt,
                "is_operational": False,
                "error_source": None,
            }
            try:
                conn.execute("PRAGMA journal_mode=DELETE")
            except BaseException as exc:  # noqa: BLE001 - TS
                errors["probe"] = exc
                params["is_operational"] = isinstance(
                    exc, sqlite3.OperationalError)
                params["error_source"] = "probe"
            verdict = _judge(params, errors)
            action = verdict.get("action")
            if action == "done":
                break
            if action == "retry":
                time.sleep(verdict["delay_ms"] / 1000)
                attempt += 1
                continue
            if action == "exhausted":
                time.sleep(verdict["delay_ms"] / 1000)
                raise errors[str(verdict["source"])]
            raise _unexpected("switch_attempt", verdict)
    elif action != "continue":
        raise _unexpected("initial", verdict)

    mode = journal_mode(conn)
    params, errors = _membership_facts("final", mode)
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "raise_runtime":
        raise RuntimeError(
            f"could not move SQLite store off WAL: journal_mode={mode!r} "
            "(want 'delete'; WAL mmaps -shm and dies SIGBUS under quota)"
        )
    if action != "pragmas":
        raise _unexpected("final", verdict)
    for pragma in verdict["pragmas"]:
        if pragma == "mmap_size":
            conn.execute("PRAGMA mmap_size=0")
        elif pragma == "synchronous":
            conn.execute(f"PRAGMA synchronous={synchronous}")
        elif pragma == "busy_timeout":
            conn.execute(f"PRAGMA busy_timeout={busy_timeout_ms}")
        else:
            raise _unexpected("final", {"action": pragma})
    return mode


def connect_no_mmap(
    path: str,
    *,
    timeout: float = 30.0,
    check_same_thread: bool = True,
    busy_timeout_ms: int = _DEFAULT_BUSY_TIMEOUT_MS,
    synchronous: str = "NORMAL",
    **connect_kwargs: Any,
) -> sqlite3.Connection:
    """Open ``path`` with the no-mmap shape applied. See ``apply_no_mmap``."""
    # database-check: 路径/超时/布尔/PRAGMA 形状先判定，
    # NaN 超时与 "false" 布尔不再照收。
    path = db_path_or_raise(path)
    timeout = connect_timeout_or_raise(timeout)
    check_same_thread = true_bool_or_raise(
        check_same_thread, "check_same_thread")
    synchronous = synchronous_or_raise(synchronous)
    busy_timeout_ms = busy_timeout_ms_or_raise(busy_timeout_ms)
    # sqlite-check: extra connect kwargs judged (uri="false" truthy
    # URI parsing, garbage isolation/detect/factory/cached).
    connect_kwargs = connect_kwargs_or_raise(connect_kwargs)
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "connect",
        "error_source": None,
    }
    conn: Any = None
    try:
        conn = sqlite3.connect(
            path, timeout=timeout,
            check_same_thread=check_same_thread, **connect_kwargs)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["probe"] = exc
        params["error_source"] = "probe"
    verdict = _judge(params, errors)
    if verdict.get("action") != "continue":
        raise _unexpected("connect", verdict)

    errors = {}
    params = {
        "phase": "apply_outcome",
        "is_exception": False,
        "error_source": None,
    }
    try:
        apply_no_mmap(conn, busy_timeout_ms=busy_timeout_ms,
                      synchronous=synchronous)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["probe"] = exc
        params["is_exception"] = isinstance(exc, Exception)
        params["error_source"] = "probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "return":
        return conn
    if action == "close_raise":
        conn.close()
        raise errors[str(verdict["source"])]
    raise _unexpected("apply_outcome", verdict)
