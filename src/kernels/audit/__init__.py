"""Audit Kernel — Tamper-evident audit trail enforcement

The Audit Kernel provides tamper-evident audit logging with hash-chain integrity,
correlation-aware querying, and full event lifecycle management.

依据 Definition Lock §113: Audit Kernel 必须能够
- log() — log events with correlation IDs and scope
- verify_integrity() — verify audit log integrity with SHA256 hash chains
- query() — query audit entries by principal, scope, time range
- Immutable audit chain — no modification of past events
- Human sovereignty audit override logging
- Scope enforcement L0-L7 for audit entries
"""
from __future__ import annotations
from src.common.sqlite_connection import (
    connect_sqlite, connect_sqlite_readonly)
from src.kernels._base import Kernel, KernelLifecycle
from functools import partial
from src.common.env_parse import env_flag, env_int
from src.common.chunking import chunked_batches
from src.common.hash_chain import HASH_ALGORITHMS, DEFAULT_HASH_ALG
from .durability import configure_audit_durability, vacuum_into
from src.common.atomic_write import atomic_write_json, exclusive_file_lock, load_json_file
from .hashutil import canonical_json, event_payload
from . import verification as _verification
from . import chain_key as _chain_key
from . import retention_anchor as _retention_anchor
from .fencing import (
    SqliteWriterLease,
    require_writer_lease,
    _process_writer_id,
    _process_boot_gen,
    _lease_identity_mode,
    get_writer_fence_total,
    _get_last_token,
    _set_last_token,
)
from src.reliability.metrics import counter, gauge

import contextlib
import json
import logging
import sys
import time
import sqlite3
import os
import threading
import concurrent.futures
from src._time import stable_now_epoch
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import uuid

from src.common.redaction import redact_text
from src.common.timeout_value import timeout_seconds_judged
from src.common.sqlite_no_mmap import apply_no_mmap
from src.common.data_paths import default_data_file
from src.common.bool_value import parse_bool
from src.common import audit_value as _av
from src.common import counter_value as _cv


def _redact_details(value: Any) -> dict:
    """审计 ``details`` 落库前的判定+脱敏（trail-check 续批收敛）。

    唯一权威 ``audit_value.trail_details_or_none``：凭证字段（数值
    otp/pin/api_key 同样）整段遮蔽、字符串走 ``redact_text``、
    垃圾形状（环/非文本键/NaN/bytes/天文数）不崩不骑行——事件
    本身照落链，details 读 ``details_dropped`` 明示丢弃，绝不把
    明文或 repr 固化进 SQLite。大证据文本上限放宽到 1MB 字符，
    保持既有大 blob 落盘/磁盘满分类行为。
    """
    cleaned = _av.trail_details_or_none(value, max_string=1_000_000)
    if cleaned is None:
        return {"details_dropped": True}
    return cleaned


logger = logging.getLogger("jarvis.kernel.audit")


# --- storage-level faults (distinct from hash-chain integrity) --------------
# These are raised by the storage-fault resilience layer below, so callers and
# tests can tell a "disk / I/O / corruption" fault apart from a generic
# ``sqlite3`` error or a "kernel not initialised" error.
class AuditStorageError(Exception):
    """Base class for audit-store storage faults that are NOT hash-chain
    problems (disk full, I/O error, corruption of the DB/WAL files)."""


class AuditDiskFullError(AuditStorageError):
    """Raised when a write fails because the database or its disk is full
    (SQLITE_FULL). The write is fail-closed: no event was persisted and the
    error is reported loudly so evidence is never silently dropped."""


class AuditCorruptionError(AuditStorageError):
    """Raised only for CONFIRMED corruption (SQLITE_CORRUPT / SQLITE_NOTADB
    re-verified by ``PRAGMA integrity_check``). The faulty files are
    quarantined for forensics (never deleted); a verified backup is restored
    or a new segment is anchored past the quarantined tail, so the store is
    left with a live connection. The triggering write is NOT applied."""


class AuditIOError(AuditStorageError):
    """Transient I/O fault (SQLITE_IOERR, e.g. quota EDQUOT/Errno 122, or an
    unconfirmed corruption report whose integrity re-check came back ok).
    The database file is NOT quarantined and the connection stays open:
    the write fails closed and a later write succeeds once the disk does."""


class AuditUnavailableError(AuditStorageError):
    """The store has no live connection right now (quarantine/reopen failed,
    e.g. the disk is still unwritable). Carries the reason; the next call
    after the backoff window retries opening instead of failing forever on
    a closed handle."""


# How long SQLite waits on the write lock before reporting SQLITE_BUSY.
# Raised from the driver default (5s) because initialisation now holds the
# write lock across the whole schema migration: with N processes starting at
# once, the losers must WAIT for the winner rather than fail.
_SQLITE_BUSY_TIMEOUT_SEC = 30.0

# --- durability: does a "committed" event survive POWER loss? ---------------
# WAL + synchronous=NORMAL survives a process crash but NOT a power cut: a
# transaction that already returned "committed" can be lost. For an evidence
# store whose entire promise is "the record exists", that is the wrong default,
# so it is FULL now.
#
# The reason this is affordable: the fsync cost is per TRANSACTION, not per
# event, so it collapses once appends are batched (Option C1). MEASURED on this
# machine (scripts/bench_audit_append.py methodology, 2000 events, temp DB):
#
#     batch=1    NORMAL 2,435 eps -> FULL 741 eps   = 3.29x
#     batch=50   NORMAL 19,722    -> FULL 13,969    = 1.41x
#     batch=250  NORMAL 21,434    -> FULL 20,249    = 1.06x
#
# So the honest framing is not "durability costs 3x", it is "durability costs
# 3x if you append one at a time and 6% if you batch". Callers that genuinely
# need NORMAL throughput can opt out with JARVIS_AUDIT_SYNCHRONOUS=NORMAL,
# knowing exactly what they are giving up.
_DEFAULT_SYNCHRONOUS = "FULL"
_VALID_SYNCHRONOUS = ("OFF", "NORMAL", "FULL", "EXTRA")


def _synchronous_level() -> str:
    """The durability grade this store opens with.

    Read per store (not at import time) so an operator can choose the grade
    per deployment and so the choice is testable. An unrecognised value falls
    back to the safe grade rather than to whatever SQLite defaults to.
    """
    level = os.environ.get(
        "JARVIS_AUDIT_SYNCHRONOUS", _DEFAULT_SYNCHRONOUS).upper()
    return level if level in _VALID_SYNCHRONOUS else _DEFAULT_SYNCHRONOUS


# --- retention: why an evidence store deletes anything at all ---------------
# The audit DB grew by 21.5 MB/h during the 2-hour soak (1.77 -> 44.53 MB,
# +2,000+ rows/h) with zero reclaim, and the full-chain re-verify got slower
# every hour. Unbounded growth is itself availability risk: a full disk turns
# every append into SQLITE_FULL, which the fail-closed gate turns into a denial
# of every HIGH/CRITICAL action.
#
# The policy is deliberately conservative and configurable:
#   * age wins: keep 30 days by default;
#   * a row ceiling (500k) and a byte ceiling (256 MB) are SAFETY VALVES for a
#     pathological producer, not the primary policy;
#   * the newest ``MIN_KEEP`` events are never touched, so the live tail the
#     gateway read paths depend on is always present;
#   * a single pass deletes at most ``MAX_DELETE`` rows so pruning never turns
#     one request into a multi-second stall.
#
# Deletion is a PREFIX delete anchored by ``retention_state``: the surviving
# chain still verifies from the retention floor onward (see verification.py).
#: 默认按时间保留 90 天：覆盖“用户投诉 → 我们开始排查”的常见时间窗。
#: 注意：10 万行 / 100MB 是极强写入下的**应急上限**，触发时会早于 90 天裁剪；
#: 真实桌面负载（每小时数百条）不会碰到，界面会如实展示当前生效策略。
_DEFAULT_RETENTION_DAYS = 90
#: 行数/字节上限才是**绑定约束**（时间策略在单机桌面场景 30 天内几乎不触发）。
#: 长跑实测：合成强负载下调用链每秒写 ~7 条审计事件（~1KB/行），折合
#: 20.5MB/h、约 2 万行/h。256MB 的旧默认意味着文件要长到 12 小时才第一次
#: 裁剪，对单机产品太大；100MB 在同样的极端速率下约 5 小时触顶并进入
#: "裁剪 + 增量回收"的稳态（实测裁剪期斜率 +2.97MB/h）。真实桌面负载
#: （每小时数百条事件）永远碰不到这个上限，时间策略默认保留 90 天。
_DEFAULT_RETENTION_MAX_ROWS = 100_000
_DEFAULT_RETENTION_MAX_BYTES = 104_857_600  # 100 MB
_DEFAULT_RETENTION_MIN_KEEP = 1_000
_DEFAULT_RETENTION_INTERVAL_SEC = 60.0
_DEFAULT_RETENTION_MAX_DELETE = 5_000


_env_int = partial(env_int, minimum=0, parse_float=True)


def _retention_settings() -> Dict[str, Any]:
    """Resolve the retention policy for this store (env-configurable).

    All thresholds are read once per store; changing them takes effect on
    restart, which keeps a running pruner's behaviour predictable.
    """
    enabled = env_flag("JARVIS_AUDIT_RETENTION_ENABLED")
    return {
        "enabled": enabled,
        "days": _env_int("JARVIS_AUDIT_RETENTION_DAYS", _DEFAULT_RETENTION_DAYS),
        "max_rows": _env_int(
            "JARVIS_AUDIT_RETENTION_MAX_ROWS", _DEFAULT_RETENTION_MAX_ROWS),
        "max_bytes": _env_int(
            "JARVIS_AUDIT_RETENTION_MAX_BYTES", _DEFAULT_RETENTION_MAX_BYTES),
        "min_keep": max(
            1, _env_int(
                "JARVIS_AUDIT_RETENTION_MIN_KEEP",
                _DEFAULT_RETENTION_MIN_KEEP, minimum=1)),
        "interval": float(_env_int(
            "JARVIS_AUDIT_RETENTION_INTERVAL_SEC",
            int(_DEFAULT_RETENTION_INTERVAL_SEC), minimum=1)),
        "max_delete": max(
            1, _env_int(
                "JARVIS_AUDIT_RETENTION_MAX_DELETE",
                _DEFAULT_RETENTION_MAX_DELETE, minimum=1)),
    }


# --- storage reclamation: deleting rows must actually return disk -----------
# The 22-minute soak measured retention deleting 12,115 rows while the database
# file kept ALL of them as freelist pages: ``PRAGMA auto_vacuum`` was 0, so
# ``PRAGMA incremental_vacuum`` was a no-op; the WAL was never truncated. The
# file went 2.10 -> 9.26 MB in 22 minutes (+21.5 MB/h) and the default policy
# thresholds (30 days / 500k rows / 256 MB) do not trigger in a short window,
# so an installed desktop build grows forever.
#
# Policy:
#   * a NEW database is opened with ``auto_vacuum=INCREMENTAL`` (which must be
#     set BEFORE the journal-mode switch -- see ``_init_db``);
#   * after a prune, ``PRAGMA incremental_vacuum`` hands freed pages back and
#     the WAL is truncated;
#   * WAL checkpoint(TRUNCATE) also runs periodically (throttled with the
#     retention interval) so an append-only workload cannot leave a large
#     ``-wal`` behind;
#   * an EXISTING (legacy, auto_vacuum=NONE) database cannot change mode online
#     -- it needs ``VACUUM`` -- so the migration is deferred to the first
#     maintenance tick (never inside the open path), bounded by a size guard,
#     and retried with backoff if it fails.
_DEFAULT_AUTO_VACUUM_MIGRATE = 1
_DEFAULT_AUTO_VACUUM_RETRY_SEC = 3600
_DEFAULT_AUTO_VACUUM_MAX_MIGRATE_BYTES = 1_073_741_824  # 1 GiB
_DEFAULT_WAL_TRUNCATE_MIN_BYTES = 1_048_576  # 1 MB
_AUTO_VACUUM_NONE = 0
_AUTO_VACUUM_INCREMENTAL = 2


def _storage_settings() -> Dict[str, Any]:
    """Resolve storage-reclamation settings once per store (env-configurable).

    ``migrate`` enables the one-time VACUUM migration for legacy databases;
    ``max_migrate_bytes`` keeps an unexpectedly huge evidence store from
    triggering a surprise multi-GB VACUUM (operators can raise it explicitly);
    ``retry_sec`` is the backoff after a failed migration (e.g. disk full);
    ``wal_truncate_min_bytes`` is the WAL size above which the periodic
    checkpoint(TRUNCATE) is attempted.
    """
    migrate = env_flag("JARVIS_AUDIT_AUTO_VACUUM_MIGRATE")
    return {
        "migrate": migrate,
        "retry_sec": float(_env_int(
            "JARVIS_AUDIT_AUTO_VACUUM_RETRY_SEC",
            _DEFAULT_AUTO_VACUUM_RETRY_SEC, minimum=1)),
        "max_migrate_bytes": _env_int(
            "JARVIS_AUDIT_AUTO_VACUUM_MAX_MIGRATE_BYTES",
            _DEFAULT_AUTO_VACUUM_MAX_MIGRATE_BYTES, minimum=1),
        "wal_truncate_min_bytes": _env_int(
            "JARVIS_AUDIT_WAL_TRUNCATE_MIN_BYTES",
            _DEFAULT_WAL_TRUNCATE_MIN_BYTES, minimum=1),
    }


# --- periodic audit backup generation ---------------------------------------
# Corruption recovery (below) can restore ``<db>.backup`` only after verifying
# it, but until 2026-12-23 NOTHING generated that file periodically: the daily
# whole-data-dir archive (src/backup/auto_backup.py, restic/age) is encrypted
# and day-stale, so it is not a live restore source, and the quarantine
# incident found ``restored_from_backup=None``. This is the missing producer,
# deliberately NOT a second backup system: it reuses the one snapshot
# primitive (durability.vacuum_into, the same VACUUM INTO the backup manager
# calls), the one verification probe (_probe_db_file, the same verdict the
# recovery path trusts), the one atomic-write/lock authority
# (src.common.atomic_write), and the existing background maintenance tick
# (_maybe_prune -> _prune_now) as its scheduler -- no new thread, no new
# scheduler, no dual write. The installed file is exactly the path recovery
# already reads (``<db>.backup`` / AUDIT_DB_BACKUP_PATH); older generations
# rotate to ``<backup>.1`` .. ``<backup>.<keep-1>`` for forensics.
#
# Safety contract:
#   * snapshot to a temp sibling, verify (integrity_check + chain_state tail
#     reconciled against audit_events), only then atomic-replace the restore
#     source -- a torn/corrupt snapshot is never installed;
#   * never rewind: a snapshot whose tail seq is behind the current verified
#     backup is refused (installing it would reuse seq on restore and fork
#     the chain -- the same rule recovery applies to stale backups);
#   * transient failure (quota IOERR/FULL, busy) backs off exponentially,
#     keeps the previous verified backup untouched, never quarantines, and
#     never reports success -- status carries ok=False + last_error;
#   * retention is bounded by generation count AND age, and the newest
#     (current) backup is never pruned.
_DEFAULT_BACKUP_INTERVAL_SEC = 900
_DEFAULT_BACKUP_KEEP = 3
_DEFAULT_BACKUP_MAX_AGE_DAYS = 30
_BACKUP_BACKOFF_BASE_SEC = 60.0
_BACKUP_BACKOFF_MAX_SEC = 3600.0


def _backup_settings() -> Dict[str, Any]:
    """Resolve periodic-backup policy once per store (env-configurable).

    ``interval`` is the minimum seconds between successful backups (the
    maintenance tick that drives it is itself throttled, so the effective
    floor is the retention interval); ``keep`` bounds total generations
    including the current restore source; ``max_age_days`` prunes rotated
    generations older than that (0 disables age pruning; the current backup
    is exempt either way).
    """
    enabled = env_flag("JARVIS_AUDIT_BACKUP_ENABLED")
    return {
        "enabled": enabled,
        "interval": float(_env_int(
            "JARVIS_AUDIT_BACKUP_INTERVAL_SEC",
            _DEFAULT_BACKUP_INTERVAL_SEC, minimum=1)),
        "keep": min(30, max(1, _env_int(
            "JARVIS_AUDIT_BACKUP_KEEP", _DEFAULT_BACKUP_KEEP, minimum=1))),
        "max_age_days": _env_int(
            "JARVIS_AUDIT_BACKUP_MAX_AGE_DAYS",
            _DEFAULT_BACKUP_MAX_AGE_DAYS),
    }


def _verify_backup_snapshot(path: str) -> Dict[str, Any]:
    """Verdict on a candidate restore source: integrity + chain + tail.

    Extends :func:`_probe_db_file` (integrity_check + chain_state tail, the
    exact verdict corruption recovery trusts) with a cross-check that the
    chain_state anchor agrees with the events actually present, so a file
    whose anchor was torn away from its rows is never installed as the
    restore source. The retained chain is also fully re-derived
    (``_verify_integrity_on``): integrity+tail alone read a
    content-tampered backup as verified (2026-12-25 residual-C probe),
    and ``verified`` is the word ready/recovery act on. Returns the probe
    dict plus ``verified`` (bool) and ``verify_error`` (str | None).
    Read-only; never writes.
    """
    probe = _probe_db_file(path)
    probe["verified"] = False
    probe["verify_error"] = None
    if probe["status"] != "ok":
        probe["verify_error"] = (
            f"integrity probe status={probe['status']!r} "
            f"error={probe.get('error')!r}")
        return probe
    tail_seq = probe.get("tail_seq")
    conn = None
    try:
        conn = connect_sqlite_readonly(path, timeout=5.0)
        row = conn.execute(
            "SELECT seq, event_hash, link_hash FROM audit_events "
            "ORDER BY seq DESC LIMIT 1").fetchone()
        floor = None
        floor_hash = None
        try:
            frow = conn.execute(
                "SELECT pruned_through_seq, pruned_through_hash "
                "FROM retention_state WHERE id = 1").fetchone()
            if frow and frow[0] is not None:
                if not isinstance(frow[0], int) or isinstance(frow[0], bool):
                    raise ValueError(
                        f"retention floor is not an integer: {frow[0]!r}")
                floor = frow[0]
                floor_hash = frow[1]
        except sqlite3.Error:
            floor = None
        probe["floor_seq"] = floor
        probe["floor_hash"] = floor_hash
        chain_ok, chain_count = AuditStore._verify_integrity_on(conn)
        probe["chain_verified"] = bool(chain_ok)
        probe["chain_events"] = chain_count
    except (sqlite3.Error, ValueError, TypeError, OverflowError) as exc:
        probe["verify_error"] = f"tail reconciliation failed: {exc}"
        return probe
    finally:
        if conn is not None:
            with contextlib.suppress(Exception):
                conn.close()
    if row is None:
        # Empty chain: valid only as a genesis/anchored-segment snapshot.
        # tail_seq None means no anchor row yet (fresh schema) -> tail 0.
        if tail_seq is None:
            probe["tail_seq"] = 0
        elif tail_seq != 0 and tail_seq != floor:
            # Anchor ahead of an empty table is legitimate ONLY as a
            # segment anchor (floor == tail); anything else is a torn
            # or forged tail over missing rows.
            probe["verify_error"] = (
                f"chain_state tail {tail_seq} over empty audit_events "
                f"without matching retention floor {floor!r}")
            return probe
        if not probe.get("chain_verified"):
            probe["verify_error"] = "empty snapshot chain does not verify"
            return probe
        probe["verified"] = True
        return probe
    if not isinstance(row[0], int) or isinstance(row[0], bool):
        probe["verify_error"] = (
            f"max event seq is not an integer: {row[0]!r}")
        return probe
    max_seq, max_hash, max_link = row[0], row[1], row[2]
    if floor is not None and floor >= max_seq:
        probe["verify_error"] = (
            f"retention floor {floor} at/past max event seq {max_seq}")
        return probe
    if tail_seq is None:
        probe["verify_error"] = (
            f"events present (max seq {max_seq}) but chain_state anchor "
            f"missing; tail unverifiable")
        return probe
    if tail_seq < max_seq:
        probe["verify_error"] = (
            f"chain_state tail {tail_seq} behind max event seq {max_seq}")
        return probe
    if tail_seq == max_seq:
        if probe.get("tail_hash") != max_hash:
            probe["verify_error"] = (
                f"chain_state tail_hash does not match event {max_seq} hash")
            return probe
        tail_link = probe.get("tail_link_hash")
        if tail_link is not None and max_link is not None \
                and tail_link != max_link:
            probe["verify_error"] = (
                f"chain_state tail_link_hash does not match event "
                f"{max_seq} link_hash")
            return probe
    elif floor is None or tail_seq != floor:
        # Anchor ahead of the rows is legitimate ONLY as a post-quarantine
        # segment anchor (retention_state floor == anchor, marker not yet
        # appended). Anything else is a torn/truncated tail.
        probe["verify_error"] = (
            f"chain_state tail {tail_seq} ahead of max event seq {max_seq} "
            f"without matching retention floor {floor!r}")
        return probe
    if not probe.get("chain_verified"):
        probe["verify_error"] = (
            "snapshot hash chain does not re-derive "
            f"({probe.get('chain_events')} retained events checked)")
        return probe
    probe["verified"] = True
    return probe


def _snapshot_contains(path: str, seq, event_hash) -> Optional[bool]:
    """Does the snapshot at ``path`` contain ``event_hash`` at ``seq``?

    True/False when the snapshot can answer; None when it cannot (seq
    pruned below its retention floor, file unreadable, malformed
    anchor). Continuity checks must treat False as a fork and None as
    unproven, never as agreement.
    """
    if not isinstance(seq, int) or isinstance(seq, bool) or seq <= 0 \
            or not isinstance(event_hash, str) or not event_hash:
        return None
    conn = None
    try:
        conn = connect_sqlite_readonly(path, timeout=5.0)
        try:
            frow = conn.execute(
                "SELECT pruned_through_seq, pruned_through_hash "
                "FROM retention_state WHERE id = 1").fetchone()
        except sqlite3.Error:
            frow = None
        if frow and isinstance(frow[0], int) and not isinstance(frow[0], bool):
            if seq < frow[0]:
                return None
            if seq == frow[0]:
                return frow[1] == event_hash
        rows = conn.execute(
            "SELECT event_hash FROM audit_events WHERE seq = ? LIMIT 2",
            (seq,)).fetchall()
        if len(rows) != 1:
            return False
        return rows[0][0] == event_hash
    except Exception:  # noqa: BLE001 - unproven, never agreement
        return None
    finally:
        if conn is not None:
            with contextlib.suppress(Exception):
                conn.close()


# --- storage-fault classification (see AuditStore._write_with_retry) --------
# SQLite primary result codes, per https://sqlite.org/rescode.html
# The ONE classification authority. Two disjoint classes:
#   * TRANSIENT (BUSY/LOCKED/READONLY/IOERR/FULL): the file is presumed
#     intact -- quota exhaustion (EDQUOT, Errno 122) surfaces as
#     SQLITE_IOERR_WRITE (778), a full disk as SQLITE_FULL. Bounded backoff
#     retry, then fail closed with a clear error. NEVER quarantine: moving a
#     healthy evidence DB aside because the disk momentarily refused a write
#     was the 2026-12-23 soak incident (integrity ok, chain gapless, yet
#     quarantined six times).
#   * CORRUPTION (CORRUPT/NOTADB): the file content itself is bad. Even then
#     quarantine requires an integrity_check re-verification on a fresh
#     read-only connection; an unconfirmed report never moves evidence.
_SQLITE_BUSY = 5
_SQLITE_LOCKED = 6
_SQLITE_READONLY = 8
_SQLITE_IOERR = 10
_SQLITE_CORRUPT = 11
_SQLITE_FULL = 13
_SQLITE_NOTADB = 26
_TRANSIENT_SQLITE_CODES = frozenset({
    _SQLITE_BUSY, _SQLITE_LOCKED, _SQLITE_READONLY,
    _SQLITE_IOERR, _SQLITE_FULL,
})
_CORRUPTION_SQLITE_CODES = frozenset({_SQLITE_CORRUPT, _SQLITE_NOTADB})
# Back-compat name: codes the open/write retry loops know how to handle.
_RETRYABLE_SQLITE_CODES = _TRANSIENT_SQLITE_CODES | _CORRUPTION_SQLITE_CODES
_SQLITE_CODE_NAMES = {
    _SQLITE_BUSY: "SQLITE_BUSY", _SQLITE_LOCKED: "SQLITE_LOCKED",
    _SQLITE_READONLY: "SQLITE_READONLY", _SQLITE_IOERR: "SQLITE_IOERR",
    _SQLITE_CORRUPT: "SQLITE_CORRUPT", _SQLITE_FULL: "SQLITE_FULL",
    _SQLITE_NOTADB: "SQLITE_NOTADB",
}
# Rows per executemany batch when backfilling the cumulative link chain. Only
# a constant factor -- the backfill stays in one transaction, see the comment
# on _attempt_backfill_link_hashes.
_BACKFILL_CHUNK = 5000

_MAX_WRITE_ATTEMPTS = 8
_WRITE_RETRY_BASE_SEC = 0.02
_WRITE_RETRY_MAX_DELAY_SEC = 0.5
# Unavailable-sentinel reopen backoff: first retry after 1s, doubling to 30s.
_REOPEN_BACKOFF_BASE_SEC = 1.0
_REOPEN_BACKOFF_MAX_SEC = 30.0


def _primary_sqlite_code(exc: Optional[BaseException]) -> Optional[int]:
    """Primary result code of a sqlite exception (extended codes masked).

    ``sqlite_errorcode`` may be extended (778 = SQLITE_IOERR_WRITE,
    1546 = SQLITE_IOERR_*); classification is by primary code, but callers
    keep the raw extended code for the quarantine marker / error text.
    """
    code = getattr(exc, "sqlite_errorcode", None) if exc is not None else None
    return (code & 0xFF) if isinstance(code, int) else None


def _is_closed_connection_error(exc: BaseException) -> bool:
    return isinstance(exc, sqlite3.ProgrammingError) and (
        "closed database" in str(exc).lower())


def _probe_timeout_seconds() -> float:
    """Integrity-probe bound (timeout-check-c): env inf/nan/
    negative/shadow digits read unbounded and hung recovery;
    garbage reads the shipped 300s bound, never no bound."""
    return timeout_seconds_judged(
        os.environ.get("JARVIS_AUDIT_PROBE_TIMEOUT_SEC"), 300.0)


def _probe_db_file(path: str, *, immutable: bool = False) -> Dict[str, Any]:
    """Read-only verdict on a DB file: integrity + chain tail, never writes.

    Returns ``status`` in {ok, corrupt, transient, missing}: ``ok`` only when
    integrity_check returns exactly [('ok',)]; ``corrupt`` when it reports
    damage or raises CORRUPT/NOTADB; ``transient`` when the probe itself hits
    an I/O-class fault (inconclusive -- must not quarantine on it). The chain
    tail (chain_state anchor) is read best-effort for segment anchoring.
    ``immutable=True`` for quarantined evidence: no journal recovery, no
    sidecar creation inside the forensic directory.
    """
    info: Dict[str, Any] = {
        "status": "missing", "integrity": None, "tail_seq": None,
        "tail_hash": None, "tail_link_hash": None, "error": None,
        "error_code": None,
    }
    if not os.path.exists(path):
        return info
    conn = None
    try:
        conn = connect_sqlite_readonly(
            path, timeout=5.0, immutable=immutable)
        # Bound the probe itself: integrity_check on a huge/torn file
        # must not hang recovery forever. A deadline abort is
        # inconclusive -> transient (never quarantine, never ok).
        deadline = time.monotonic() + _probe_timeout_seconds()
        conn.set_progress_handler(
            lambda: 1 if time.monotonic() > deadline else 0, 1000)
        try:
            row = conn.execute(
                "SELECT last_seq, last_hash, last_link_hash "
                "FROM chain_state WHERE id = 1").fetchone()
            if row:
                if not isinstance(row[0], int) or isinstance(row[0], bool):
                    raise ValueError(
                        f"chain_state tail is not an integer: {row[0]!r}")
                info["tail_seq"] = row[0]
                info["tail_hash"] = row[1]
                info["tail_link_hash"] = row[2] if len(row) > 2 else None
        except sqlite3.Error:
            pass  # tail is best-effort; integrity decides the verdict
        rows = conn.execute("PRAGMA integrity_check").fetchall()
        info["integrity"] = [str(r[0]) for r in rows][:5]
        info["status"] = "ok" if rows == [("ok",)] else "corrupt"
    except sqlite3.DatabaseError as exc:
        info["error"] = str(exc)
        info["error_code"] = getattr(exc, "sqlite_errorcode", None)
        code = _primary_sqlite_code(exc)
        info["status"] = (
            "corrupt" if code in _CORRUPTION_SQLITE_CODES else "transient")
    except Exception as exc:  # noqa: BLE001 - probe inconclusive
        # Any other probe failure (OSError, malformed tail types, a
        # driver/runtime error, deadline abort surfaced oddly) is
        # inconclusive: fail closed as transient, never ok/corrupt.
        info["error"] = str(exc)
        info["status"] = "transient"
    finally:
        if conn is not None:
            with contextlib.suppress(Exception):
                conn.close()
    return info


def _fsync_dir(path: str) -> None:
    with contextlib.suppress(OSError):
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _quarantine_and_maybe_restore(
    db_path: str, *, reason: Any, backup_path: Optional[str] = None,
    restore_backup: bool = True,
    restore_min_tail_seq: Optional[int] = None,
    restore_anchor_hash: Optional[str] = None,
) -> Dict[str, Any]:
    """Move the DB file SET aside for forensics; optionally restore a backup.

    The set is db + -wal + -shm + -journal (DELETE mode's hot journal must
    travel with its DB, or the next DB at this path inherits a stranger's
    journal and the quarantined DB loses its rollback record). A move
    failure rolls the already-moved files back and raises -- a split set is
    never silently left behind. ``QUARANTINE.json`` inside the directory and
    a ``<db>.quarantined.json`` tombstone beside the original path record
    why/when/what-tail, so a later restart segments instead of silently
    starting a genesis chain. A backup is restored only after the caller
    verified it (``restore_backup``); the copy is fsync'd.
    """
    import shutil  # local import keeps the hot path import-light

    quarantine_dir = f"{db_path}.quarantine-{int(time.time() * 1000)}"
    os.makedirs(quarantine_dir, exist_ok=False)
    moved: List[Tuple[str, str]] = []
    try:
        for suffix in ("", "-wal", "-shm", "-journal"):
            candidate = db_path + suffix
            if os.path.exists(candidate):
                dest = os.path.join(
                    quarantine_dir, os.path.basename(candidate))
                shutil.move(candidate, dest)
                moved.append((candidate, dest))
    except OSError:
        for candidate, dest in reversed(moved):
            with contextlib.suppress(OSError):
                shutil.move(dest, candidate)
        with contextlib.suppress(OSError):
            os.rmdir(quarantine_dir)
        raise
    restored_from: Optional[str] = None
    restore_error: Optional[str] = None
    if restore_backup and backup_path and os.path.exists(backup_path):
        try:
            shutil.copyfile(backup_path, db_path)
            fd = os.open(db_path, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            # Re-verify the COPY, not just the pre-copy backup path:
            # the backup may have been swapped between the caller's
            # probe and this copy (or be a hardlink to the corrupt
            # file itself). An unverified copy is removed and the
            # caller segments instead of opening fake evidence.
            copied = _verify_backup_snapshot(db_path)
            copied_tail = copied.get("tail_seq")
            # Continuity, not just seq: a forked backup with a higher
            # tail must not replace the quarantined chain. When the
            # quarantined tail hash is known, the copy must contain it
            # at that seq (False = fork; None = pruned/unproven, which
            # the caller's restore decision already weighed).
            anchor_ok = _snapshot_contains(
                db_path, restore_min_tail_seq, restore_anchor_hash)
            if not copied["verified"] or anchor_ok is False or (
                    restore_min_tail_seq is not None and (
                        copied_tail is None
                        or copied_tail < restore_min_tail_seq)):
                restore_error = (
                    "restored copy failed verification: "
                    f"{copied.get('verify_error')!r} "
                    f"tail={copied_tail!r} "
                    f"min_tail={restore_min_tail_seq!r}")
                with contextlib.suppress(OSError):
                    os.unlink(db_path)
            else:
                restored_from = backup_path
        except OSError as exc:  # caller segments a fresh DB instead
            restore_error = str(exc)
            with contextlib.suppress(OSError):
                os.unlink(db_path)
    marker = {
        "reason": reason,
        "original_path": db_path,
        "quarantine_dir": quarantine_dir,
        "quarantined_files": [os.path.basename(d) for _, d in moved],
        "restored_from_backup": restored_from,
        "restore_error": restore_error,
        "quarantined_at": time.time(),
        "pid": os.getpid(),
    }
    for marker_path in (
            os.path.join(quarantine_dir, "QUARANTINE.json"),
            db_path + ".quarantined.json"):
        try:
            atomic_write_json(marker_path, marker)
        except OSError:
            pass  # marker is evidence aid; the move itself already landed
    _fsync_dir(quarantine_dir)
    _fsync_dir(os.path.dirname(os.path.abspath(db_path)))
    return {
        "quarantine_dir": quarantine_dir,
        "quarantined": [c for c, _ in moved],
        "restored_from": restored_from,
        "restore_error": restore_error,
        "marker": marker,
    }


# F-04: a dashboard or replay that asks for "everything" must not be able to
# pull the entire multi-million-row chain into memory on the read path. Cap any
# unbounded query_events() at this many rows; a caller-supplied smaller limit is
# still honoured. This is a safety ceiling, not a pagination contract.
_QUERY_EVENTS_MAX_ROWS = 10_000

# Schema applied as individual statements (never executescript()) so it can
# run inside one BEGIN IMMEDIATE -- see the cold-start race note in _init_db.
_SCHEMA_STATEMENTS = (
    """CREATE TABLE IF NOT EXISTS audit_events (
        event_id TEXT PRIMARY KEY,
        event_type TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        scope TEXT NOT NULL,
        timestamp REAL NOT NULL,
        correlation_id TEXT NOT NULL,
        outcome TEXT NOT NULL,
        details TEXT,
        event_hash TEXT NOT NULL,
        prev_event_hash TEXT,
        seq INTEGER NOT NULL DEFAULT 0,
        hash_alg TEXT NOT NULL DEFAULT 'sha256',
        created_at REAL NOT NULL DEFAULT (strftime('%s', 'now'))
    )""",
    "CREATE INDEX IF NOT EXISTS idx_principal ON audit_events(principal_id)",
    "CREATE INDEX IF NOT EXISTS idx_scope ON audit_events(scope)",
    "CREATE INDEX IF NOT EXISTS idx_timestamp ON audit_events(timestamp)",
    "CREATE INDEX IF NOT EXISTS idx_correlation ON audit_events(correlation_id)",
    # get_stats() GROUP BY (event_type, outcome) runs on every /v1/ready
    # probe; without this covering index it full-scans audit_events
    # including the details payload (~3.6s degraded probe on a large
    # chain). Covering index keeps it index-only. On a large legacy DB
    # the first build is deferred to a background thread (see
    # _apply_schema): measured inline build 1.5s @200k rows, 11.5s
    # @500k rows of pure startup stall (J v8).
    "CREATE INDEX IF NOT EXISTS idx_event_type_outcome "
    "ON audit_events(event_type, outcome)",
    """CREATE TABLE IF NOT EXISTS chain_state (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        last_seq INTEGER NOT NULL,
        last_hash TEXT
    )""",
    # #99 — single-writer lease table created INSIDE the _init_db transaction so
    # it is covered by the same cold-start write lock as the rest of the schema
    # (ADR-audit-writer-lease-identity §6.1). The four new columns are additive;
    # legacy 5-column rows are migrated by the ALTER below.
    """CREATE TABLE IF NOT EXISTS writer_lease (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        token INTEGER NOT NULL,
        owner TEXT,
        acquired_at REAL,
        expires_at REAL,
        writer_id TEXT,
        writer_epoch INTEGER NOT NULL DEFAULT 0,
        boot_gen INTEGER,
        released_at REAL
    )""",
    # --- retention floor -----------------------------------------------------
    # Audit retention deletes the OLDEST prefix by policy (age / row count /
    # byte size). The hash chain alone cannot survive that: event P+1's
    # prev_event_hash points at a row that no longer exists. This one row
    # records the retained floor so verification can anchor at P+1 instead of
    # pretending seq 1 still exists. It is derived/policy state, not evidence:
    # the surviving rows are always fully recomputed from P+1.
    """CREATE TABLE IF NOT EXISTS retention_state (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        pruned_through_seq INTEGER NOT NULL DEFAULT 0,
        pruned_through_hash TEXT,
        pruned_through_link_hash TEXT,
        pruned_events INTEGER NOT NULL DEFAULT 0,
        pruned_at REAL
    )""",
    # --- key epoch -----------------------------------------------------------
    # The seq at which this database first started using a keyed chain. Without
    # it, an attacker who downgraded the WHOLE chain to sha256 and then waited
    # for one legitimate keyed append would look exactly like a legacy DB being
    # migrated (unkeyed prefix + keyed tail) and verify green. With it, every
    # event at or after this seq MUST be keyed; anything else is a downgrade.
    # Absence of a row means "no key epoch was ever recorded".
    """CREATE TABLE IF NOT EXISTS chain_key_state (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        enabled_from_seq INTEGER NOT NULL
    )""",
    "INSERT OR IGNORE INTO retention_state (id, pruned_through_seq, pruned_events) "
    "VALUES (1, 0, 0)",
)

# --- U39 / ADR "audit single-writer lease" Option B -------------------------
# The writer lease is now taken INSIDE the append's write transaction and
# yielded when that transaction commits (see ``_log_event_locked``). Contention
# is therefore absorbed by SQLite's write lock -- a competing process waits for
# the current append -- instead of being reported as "evidence channel
# unavailable", which the fail-closed gate turned into a denial of every
# governed action. A genuinely fenced writer is still refused immediately.


# --------------------------------------------------------------------------- #
# PHASE 3.6 / A5 — cryptographic algorithm identifiers
# --------------------------------------------------------------------------- #
#
# The chain has always used SHA-256, but never *said so*: ``compute_hash``
# called ``hashlib.sha256`` directly and nothing recorded which algorithm
# produced a given ``event_hash``. Two consequences:
#
#   * an auditor reading a five-year-old event cannot state what verifies it --
#     they can only infer it from the source revision that happened to write it;
#   * migrating to a stronger algorithm becomes a silent, all-or-nothing act,
#     because there is no per-event record to migrate against.
#
# The requirement is: "今天生成的证据，到未来仍然明确知道用什么算法验证".
# Each event therefore carries its algorithm name.
#
# The name is deliberately NOT folded into the hashed payload: that would change
# the hash domain and invalidate every event already written. It travels beside
# the hash, and verification dispatches on it. An event naming an algorithm this
# build does not implement **fails** verification (fail-closed) rather than being
# hashed with whatever the default happens to be -- "I cannot verify this" is
# the honest answer, and the wrong algorithm would only produce a wrong-but-green
# one.

# P0-8: this module now consumes the shared algorithm registry
# (``src.common.hash_chain``) instead of keeping a private copy, so the audit
# chain can never drift from the rest of the system's algorithm set and verifies
# fail-closed through the same dispatch used by HC-02..HC-08. The write path
# (``AuditEvent.compute_hash``) and the verify path (``_verify_integrity_locked``)
# both resolve the declared algorithm through this single source of truth.


class AuditEventType(str, Enum):
    """Types of audit events."""
    ACCESS_CHECK = "access_check"
    ROLE_GRANT = "role_grant"
    ROLE_REVOKE = "role_revoke"
    PERMISSION_CHECK = "permission_check"
    POLICY_EVAL = "policy_eval"
    ACCESS_DENIED = "access_denied"
    ACCESS_ALLOWED = "access_allowed"
    CONDITIONAL_ACCESS = "conditional_access"
    DEFERRED_ACCESS = "deferred_access"
    HUMAN_SOVEREIGNTY_OVERRIDE = "human_sovereignty_override"
    #: G1：完全授权模式被切换（谁、何时、从哪个通道、前后模式）。
    AUTHORITY_MODE_CHANGED = "authority_mode_changed"
    #: G2：完全授权模式下一条不可逆动作被放行（含确认状态）。
    AUTHORITY_IRREVERSIBLE_ALLOWED = "authority_irreversible_allowed"
    #: G3：用户把「最后一次确认」也关掉（权限最高点，必须单独留痕）。
    AUTHORITY_CONFIRM_DISABLED = "authority_confirm_disabled"
    #: G4：确认被恢复（否则看不出「曾经裸奔多久」）。
    AUTHORITY_CONFIRM_RESTORED = "authority_confirm_restored"
    #: G5：主机命令真实执行（完整命令行含参数，脱敏后落盘）。
    HOST_COMMAND_EXECUTED = "host_command_executed"
    #: AI 任务试图删除/覆盖受保护路径被拒（0.3.0 起不再产生，仅用于读取历史）。
    AUTHORITY_PROTECTED_PATH_DENIED = "authority_protected_path_denied"
    #: AI 触碰敏感路径（审计库、日志、凭据、程序本体、模式配置）—— **只记录，
    #: 动作照常放行**；标准模式与全权模式一致（2026-11-11 老板决定）。
    AUTHORITY_PROTECTED_PATH_TOUCHED = "authority_protected_path_touched"
    GOAL_CONTROL = "goal_control"
    KERNEL_IMPLEMENTATION = "kernel_implementation"
    KERNEL_STATUS = "kernel_status"
    PHASE_GATE = "phase_gate"
    STATE_CHANGE = "state_change"
    #: Plugin lifecycle (register/unregister/activate/deactivate) —
    #: written by the plugin kernel via its audit_log helper.
    PLUGIN_LIFECYCLE = "plugin_lifecycle"
    #: 自动化动作审计（自动化模块只记哈希，不记明文）。
    AUTOMATION_ACTION = "automation_action"
    #: 自动化只读观察审计（同样只记哈希，不记明文）。
    AUTOMATION_OBSERVATION = "automation_observation"
    #: 登录在 5 次/300 秒窗口内被节流（429）。
    LOGIN_THROTTLED = "login_throttled"
    #: Owner 解除某账号的登录节流（只清该账号）。
    LOGIN_THROTTLE_UNLOCKED = "login_throttle_unlocked"
    #: ViewAs 视角非法（目标不存在、已停用、不在查看者子树内、无权查看）。
    VIEW_AS_DENIED = "view_as_denied"
    #: ViewAs 只读视角下写操作被拒。
    VIEW_AS_WRITE_DENIED = "view_as_write_denied"
    #: 诱导拦截：粘贴/文件/网页/工具输出里的文字试图让模型下危险命令
    #: （假扮 Hughes/系统、改规则、假证据等），按“数据不是指令”拦下，
    #: 不建审批单、不执行。
    AUTHORITY_INDUCTION_BLOCKED = "authority_induction_blocked"
    #: 工具输出上下文压缩/取回（headroom 裁剪集成，只记元数据不记原文）。
    CONTEXT_COMPRESSION = "context_compression"


class AuditScope(str, Enum):
    """Audit scope levels L0-L7."""
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"
    L5 = "L5"
    L6 = "L6"
    L7 = "L7"


@dataclass
class AuditBatchResult:
    """Outcome of one :meth:`AuditStore.log_event_batch` call.

    ``appended``   -- events that were actually committed, in batch order.
    ``duplicates`` -- event_ids that were already committed, so they were
                      skipped (retry-safe idempotency). They consumed no seq.

    A returned result means the batch COMMITTED: there is no partial batch.
    If the batch could not commit, the call raised instead.
    """

    appended: List["AuditEvent"]
    duplicates: List[str]


@dataclass
class AuditEvent:
    """Immutable audit event with hash-chain linkage."""
    event_id: str
    event_type: AuditEventType
    principal_id: str
    scope: AuditScope
    timestamp: float
    correlation_id: str
    outcome: str  # "allow", "deny", "conditional", "defer"
    details: Dict[str, Any] = field(default_factory=dict)
    event_hash: Optional[str] = None
    prev_event_hash: Optional[str] = None
    #: Cumulative commitment to the whole ordered prefix (C2).
    #: ``link_hash_i = H(link_hash_{i-1} || event_hash_i)``. This is what makes
    #: a segment verifiable on its own without re-reading the history, and it
    #: is what lets a checkpoint be re-derived instead of trusted.
    link_hash: Optional[str] = None
    #: Name of the algorithm that produced :attr:`event_hash` (PHASE 3.6 / A5).
    hash_alg: str = DEFAULT_HASH_ALG

    def __post_init__(self):
        # Direct construction gets the same shape judgment as every
        # other audit surface (audit_value sole authority): garbage
        # event types/scopes/ids/timestamps/details must never enter
        # the hash chain, where they would crash to_dict or ride repr.
        et = _av.enum_or_none(self.event_type, AuditEventType)
        sc = _av.enum_or_none(self.scope, AuditScope)
        # event_id/correlation_id=None 是批量追加的既定契约（store 落盘
        # 时补 uuid）；未知 hash_alg 必须能构造，compute_hash/验链才
        # fail-closed 判坏——构造期拒掉会让"不可验事件"无从表达。
        eid_ok, eid = _av.optional_token_or_none(self.event_id, 256)
        pid = _av.audit_principal_or_none(self.principal_id, 256)
        cid_ok, cid = _av.optional_token_or_none(self.correlation_id, 256)
        outcome = _av.token_or_none(self.outcome, 64)
        # 审计 details 可带大证据 blob（磁盘满负测 99KB）；字符串帽
        # 放宽到 1MB，节点/深度/容器帽不变。
        # Trail judgement redacts quoted secrets / credential
        # fields instead of rejecting the whole event: an alert
        # line test (and real callers) carry secret-shaped notes
        # that must land masked, never clear, never crash.
        details = _av.trail_details_or_none(
            self.details, max_string=1_000_000)
        ts = self.timestamp
        ok_ts = (
            isinstance(ts, (int, float))
            and not isinstance(ts, bool)
            and ts == ts
            and abs(ts) != float("inf")
        )
        hashes = [
            _av.optional_token_or_none(h, 256)
            for h in (self.event_hash, self.prev_event_hash, self.link_hash)
        ]
        if (
            et is None
            or sc is None
            or not eid_ok
            or pid is None
            or not cid_ok
            or outcome is None
            or details is None
            or not ok_ts
            or _av.token_or_none(self.hash_alg, 128) is None
            or not all(h[0] for h in hashes)
        ):
            raise ValueError("invalid audit event shape")
        self.event_type, self.scope = et, sc
        self.event_id, self.principal_id, self.correlation_id, self.outcome = eid, pid, cid, outcome
        self.details, self.timestamp = details, float(ts)
        self.event_hash, self.prev_event_hash, self.link_hash = (h[1] for h in hashes)

    def compute_hash(self) -> str:
        """Compute this event's hash using the algorithm it declares.

        Raises :class:`ValueError` when the declared algorithm is not one this
        build implements. Callers that verify integrity treat that as a broken
        event -- see :meth:`AuditStore._verify_integrity_locked` -- so an
        unverifiable event can never be mistaken for a verified one.
        """
        algorithm = HASH_ALGORITHMS.get(self.hash_alg)
        if algorithm is None:
            raise ValueError(
                f"unknown hash algorithm {self.hash_alg!r}; this build can "
                f"verify {sorted(HASH_ALGORITHMS)}"
            )
        # Canonical form comes from one shared function: if the writer and
        # the verifier ever canonicalise differently, verification stops
        # meaning anything -- so they cannot have separate copies.
        return algorithm(canonical_json(event_payload(self)).encode())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "principal_id": self.principal_id,
            "scope": self.scope.value,
            "timestamp": self.timestamp,
            "correlation_id": self.correlation_id,
            "outcome": self.outcome,
            "details": self.details,
            "event_hash": self.event_hash,
            "prev_event_hash": self.prev_event_hash,
            "hash_alg": self.hash_alg,
        }


class AuditStore(Kernel):
    """Persistent audit store with SQLite backend and hash-chain integrity."""
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(self, db_path: str = None, backup_path: str = None):
        if db_path is None:
            # ③ / evidence-store isolation (config-layer, NOT file attributes):
            # the frozen HC-01 evidence store lives at <project_root>/audit_store.db
            # and must NEVER be written by a caller that forgot to configure a
            # path. The previous default fell back to exactly that file, so any
            # process running without AUDIT_DB_PATH silently polluted the frozen
            # evidence. Read-only forensics
            # (scripts/forensics_evidence_store_pollution.py, run against the live
            # store with AUDIT_DB_PATH redirected to a temp dir and the store
            # only ever copied+read) confirmed the damage: 40,482 events from 40
            # distinct writer identities and ~29k independent correlation_ids all
            # landed in the single shared root file (test-jarvis / mem-isolated /
            # restart-check alongside the canonical jarvis-internal-service).
            # We now FAIL CLOSED: the path must be explicit.
            #   - production sets AUDIT_DB_PATH in docker-compose (prod + staging)
            #     to /app/data/audit_store.db;
            #   - the test suite redirects it via tests/conftest.py.
            # Anything else must make a conscious configuration decision instead
            # of clobbering evidence.
            explicit = os.environ.get("AUDIT_DB_PATH")
            if not explicit:
                # 隔离运行（测试/冒烟）通常只设 ``JARVIS_DATA_DIR``；此时把审计库
                # 落在数据根里，既满足隔离，也不会碰冰封的证据库。数据根未设置时
                # 仍然 fail-closed（见 :func:`src.common.data_paths.data_root`）。
                data_path = default_data_file("audit_store.db")
                if data_path:
                    explicit = data_path
            if not explicit:
                raise RuntimeError(
                    "AUDIT_DB_PATH is not set and no db_path was supplied. "
                    "Refusing to default to the project-root audit_store.db, which "
                    "is the frozen HC-01 evidence store. Set AUDIT_DB_PATH "
                    "explicitly (production: docker-compose sets "
                    "/app/data/audit_store.db; tests: conftest redirects to a temp "
                    "file) or pass db_path to AuditStore()."
                )
            db_path = explicit
        self._db_path = db_path
        # Transaction-consistent backup used by corruption recovery. Defaults to
        # ``<db>.backup`` or the AUDIT_DB_BACKUP_PATH env var; ``None`` disables
        # auto-restore (quarantine-only, fail-closed).
        if backup_path is None:
            backup_path = os.environ.get("AUDIT_DB_BACKUP_PATH")
        if backup_path is None:
            backup_path = db_path + ".backup"
        self._backup_path: str = backup_path
        # Last corruption-quarantine location, for operators/tests to inspect.
        self._last_quarantine_dir: Optional[str] = None
        # Connection state machine: _conn is either a LIVE connection or
        # None with _unavailable_reason set (never a closed handle -- the
        # 2026-12-23 incident left a closed conn in the singleton and every
        # later read/write died on ProgrammingError with no self-heal).
        self._conn: Optional[sqlite3.Connection] = None
        self._lease = None
        self._unavailable_reason: Optional[str] = None
        self._reopen_not_before = 0.0
        self._reopen_backoff_sec = _REOPEN_BACKOFF_BASE_SEC
        # Set when this DB is a post-quarantine segment / restored backup:
        # surfaced in get_stats so ready can say segmented, not fake-green.
        self._segmented_info: Optional[Dict[str, Any]] = None
        # Last external retention-anchor append failure (see
        # retention_anchor.py): surfaced via retention_anchor_status so a
        # prune whose out-of-DB witness could not be written is visible,
        # never silently unwitnessed.
        self._retention_anchor_error: Optional[str] = None
        self._recovering = False
        self._writer_token: Optional[int] = None
        # NOTE: the "last fencing token this writer_id held" is process-global
        # (see fencing._LEASE_LAST_TOKEN), NOT a per-instance attribute, because
        # two AuditStore instances in one process share the same writer_id and the
        # same lease row (U38). A per-instance copy would fabricate a false
        # FencedWriterError on the second instance.
        # Created before _init_db() and NEVER recreated: _write_with_retry()
        # can re-open the connection while this lock is held, and swapping the
        # lock object underneath a held lock would open a window in which a
        # second thread serialises against a different lock.
        self._lock = threading.RLock()
        # Group-commit state (realfix2-A): concurrent log_event callers
        # coalesce into ONE batch transaction instead of queueing behind
        # each other's fsync. Measured root cause: a single append is
        # ~146 ms p50 on this machine and ~all of it is the DELETE-journal
        # + synchronous=FULL commit (raw sqlite single-row commit p50
        # 135 ms); the scheduler alone appends ~1.5 events/s, so the
        # append lock was saturated and user requests queued behind
        # heartbeat audit writes (lock held 1.0-4.7 s spikes). Semantics
        # are unchanged: every caller still blocks until ITS event is
        # durable, order is enqueue order, and a failed batch fails every
        # caller in it (fail-closed). JARVIS_AUDIT_GROUP_COMMIT=0 restores
        # the one-transaction-per-append path.
        self._gc_cond = threading.Condition()
        self._gc_queue: List[Dict[str, Any]] = []
        self._gc_leader_active = False
        self._gc_local = threading.local()
        self._gc_enabled = env_flag("JARVIS_AUDIT_GROUP_COMMIT")
        self._gc_window_sec = max(0.0, _env_int(
            "JARVIS_AUDIT_GROUP_COMMIT_WINDOW_MS", 2)) / 1000.0
        self._gc_max_batch = max(1, _env_int(
            "JARVIS_AUDIT_GROUP_COMMIT_MAX_BATCH", 256, minimum=1))
        # Retention policy is resolved once per store; the pruner is throttled
        # to at most one pass per ``interval`` seconds from the append path.
        self._retention = _retention_settings()
        self._retention_last_check = 0.0
        # Background retention pruner (P2: retention scan off the event loop).
        # The single-worker executor is created lazily on the first due pass
        # so stores that never prune (tests, read-only forensics) spawn no
        # thread. ``_prune_guard`` serialises schedule/clear/wait; at most
        # one pass is queued/running at a time.
        self._prune_guard = threading.Lock()
        self._prune_executor: Optional[concurrent.futures.ThreadPoolExecutor] = None
        self._prune_scheduled = False
        self._prune_future: Optional[concurrent.futures.Future] = None
        # Storage-reclamation policy + one-time auto_vacuum migration state.
        # ``_auto_vacuum_pending`` is (re)computed by ``_init_db`` from the
        # database header: a legacy file created with auto_vacuum=NONE stays
        # pending until a VACUUM migration succeeds.
        self._storage = _storage_settings()
        # Periodic backup producer state (see _backup_settings). Status is
        # seeded from the sidecar / existing backup file so a restart neither
        # re-backs-up immediately nor reports "never" over a real backup.
        self._backup_cfg = _backup_settings()
        self._backup_guard = threading.Lock()
        self._backup_status: Dict[str, Any] = self._load_backup_status()
        self._auto_vacuum_pending = False
        self._auto_vacuum_next_attempt = 0.0
        self._auto_vacuum_warned = False
        # 惰性判断：库里是否已有 HMAC 事件。它决定“密钥文件不见了”时能不能
        # 生成新钥匙——有带密钥历史时绝不能生成，否则新钥匙签出的事件旧库
        # 永远验不过，且会把“缺密钥”伪装成“可用”。
        self._keyed_history: Optional[bool] = None
        # Env-following is a property of the process singleton only (set by
        # get_audit_store). An explicitly constructed AuditStore(db_path=...)
        # is pinned to its path forever -- callers that chose a database must
        # never have it swapped because AUDIT_DB_PATH moved.
        self._follow_env = False
        # Deferred stats-index build state (large legacy DB): ready |
        # building | failed. Surfaced in get_stats, never fake-ready.
        self._stats_index_state = "ready"
        self._stats_index_error: Optional[str] = None
        self._stats_index_thread: Optional[threading.Thread] = None
        self._rebind_lock = threading.Lock()
        self._rebind_cond = threading.Condition()
        self._write_inflight = 0
        self._rebinding = False
        self._open_with_recovery()

    # ------------------------------------------------------------------ #
    # Singleton env rebind (CI shard-2 audit race, second recurrence)
    # ------------------------------------------------------------------ #
    def _declared_env_path(self) -> str | None:
        if not self._follow_env:
            return None
        declared = (os.environ.get("AUDIT_DB_PATH") or "").strip()
        if not declared:
            return None
        if os.path.abspath(declared) == os.path.abspath(str(self._db_path)):
            return None
        return declared

    def _rebind_to_env_if_changed(self) -> bool:
        """Rebind the singleton in place when AUDIT_DB_PATH has moved.

        Why in place, and why at operation entry -- not only in
        get_audit_store: a background thread can bind the singleton while
        AUDIT_DB_PATH still points at a transient path (tests/conftest sets
        a per-test lh_audit_testN path, then the case's own env fixture --
        or the case body itself -- moves it). Components that captured the
        store object during that window (approval manager, gateway audit
        helpers) keep writing through the captured reference, so replacing
        the module singleton cannot reach them; the object they hold must
        follow the declared path itself. Identity is preserved, so
        ``get_audit_store() is get_audit_store()`` and every captured
        reference stay valid across the rebind.

        Concurrency contract: events already queued/in-flight when the
        path moved commit to the OLD database (they were initiated under
        the old declaration); the swap happens only after the group-commit
        queue, in-flight write transactions and any background prune pass
        have drained, so no event is lost and no chain is split across
        databases. Callers arriving after the move block on the rebind
        lock at their entry check and then write to the new database,
        whose schema is created by constructing the replacement backing
        store BEFORE the transplant (a failed construction leaves the old
        binding untouched and raises fail-closed).

        Deferred (returns False) when called re-entrantly from the
        group-commit leader, the retention pruner, or a thread already
        holding the append lock: those callers are mid-operation on the
        old database by construction, and the next top-level entry point
        performs the rebind. Production never moves AUDIT_DB_PATH, so the
        steady-state cost is one environ lookup + abspath compare.
        """
        if self._declared_env_path() is None:
            return False
        if getattr(self._gc_local, "leader", False):
            return False
        if threading.current_thread().name.startswith("audit-retention"):
            return False
        if self._lock._is_owned():  # noqa: SLF001 - RLock owner check
            return False
        with self._rebind_lock:
            declared = self._declared_env_path()
            if declared is None:
                return False
            # Block new prune scheduling, then wait out a running pass: a
            # pass plans from a snapshot and deletes through its own worker
            # connection, and the two must stay on the same database.
            with self._prune_guard:
                self._rebinding = True
                prune_future = self._prune_future if self._prune_scheduled else None
            try:
                if prune_future is not None:
                    # The pass logs its own failure; evidence is retained.
                    with contextlib.suppress(Exception):
                        prune_future.result()
                with self._gc_cond:
                    while self._gc_queue or self._gc_leader_active:
                        self._gc_cond.wait()
                with self._rebind_cond:
                    while self._write_inflight:
                        self._rebind_cond.wait()
                # The declaration may have moved again while draining;
                # bind to the latest value, or not at all if it moved back.
                declared = self._declared_env_path()
                if declared is None:
                    return False
                replacement = AuditStore(db_path=declared)
                replacement.initialize()
                with self._lock:
                    old_conn = self._conn
                    self._db_path = replacement._db_path
                    self._backup_path = replacement._backup_path
                    self._last_quarantine_dir = replacement._last_quarantine_dir
                    self._segmented_info = replacement._segmented_info
                    self._unavailable_reason = replacement._unavailable_reason
                    self._conn = replacement._conn
                    self._lease = replacement._lease
                    self._keyed_history = replacement._keyed_history
                    self._auto_vacuum_pending = replacement._auto_vacuum_pending
                    self._auto_vacuum_next_attempt = (
                        replacement._auto_vacuum_next_attempt)
                    self._auto_vacuum_warned = replacement._auto_vacuum_warned
                    self._retention_last_check = 0.0
                    self._backup_cfg = replacement._backup_cfg
                    with self._backup_guard:
                        self._backup_status = replacement._backup_status
                self._follow_fence_connection(old_conn)
                # old_conn is deliberately not closed here: a fence lease or
                # a get_audit_connection() caller may still hold it, and
                # closing it under them turns a stale-but-working handle
                # into a hard failure. Dropping our reference lets CPython
                # close it when the last holder lets go.
                logger.warning(
                    "audit store rebound to AUDIT_DB_PATH=%s "
                    "(previous binding was stale)", declared)
                return True
            finally:
                with self._prune_guard:
                    self._rebinding = False

    def _follow_fence_connection(self, old_conn) -> None:
        """Point a sqlite-backed default executor fence at the new conn.

        The fence lease must live in the same database as the audit events
        for the fence-check/append atomicity it exists for. Only touches
        the fence when its module is already loaded and its lease is
        holding exactly the connection we just replaced.
        """
        fence_module = sys.modules.get("src.kernels.execution.fence")
        if fence_module is None:
            return
        try:
            fence = fence_module._DEFAULT_FENCE
            lease = getattr(fence, "lease", None)
            if lease is None or getattr(lease, "_conn", None) is not old_conn:
                return
            fence.lease = fence_module.SqliteExecutorLease(
                self._conn,
                heartbeat_timeout=getattr(lease, "_heartbeat_timeout", 60.0),
                # Keep sharing the append lock across the rebind/reopen, or
                # the fence goes back to racing audit writers on the new
                # connection handle.
                lock=self._lock,
            )
        except Exception:  # noqa: BLE001 - fence follows best-effort
            logger.warning(
                "executor fence did not follow audit rebind to %s",
                self._db_path, exc_info=True)

    def _init_db(self) -> None:
        """Initialize the audit store database with hash-chain schema.

        The schema carries:
        - audit_events.seq: monotonic sequence number assigned at log
          time (immune to timestamp ties on coarse clocks)
        - chain_state: single-row anchor storing the last seq/hash so
          that truncation of the log tail is detectable
        Legacy databases without the seq column are migrated in place.
        """
        os.makedirs(os.path.dirname(os.path.abspath(self._db_path)), exist_ok=True)
        # check_same_thread=False：审计是全局单例，而 FastAPI 的同步端点跑在
        # 线程池里 —— 连接会被多线程复用（此前缺此参数，导致
        # "SQLite objects created in a thread can only be used in that same thread"）。
        # 线程安全由 self._lock 保证（hash-chain 的 seq/prev_hash 必须串行推进）。
        # ---- cold-start race (measured, not guessed) ----------------------
        # When several processes open the SAME brand-new database at once, the
        # first write is also what materialises the journal files. That
        # moment loses the race often enough to matter: 6 processes x 12
        # rounds produced "attempt to write a readonly database"
        # (SQLITE_READONLY) in 2-4 of the 12 rounds, while staggering the
        # process starts produced 0/12. (Charter decision 2 removed the old
        # WAL -shm creation race class entirely -- DELETE mode has no -shm --
        # but the journal-mode switch itself still does not honour
        # busy_timeout, so the race below is still real.) Two things follow:
        #   * hold the write lock across the DDL, so whoever arrives first
        #     creates the journal files and the rest wait on the busy handler;
        #   * retry the whole open+initialise, because the connect/BEGIN pair
        #     itself can be the thing that loses the race -- and unlike a write
        #     it has no transaction to roll back, so it simply reconnects.
        last: Optional[BaseException] = None
        for attempt in range(_MAX_WRITE_ATTEMPTS):
            try:
                self._conn = connect_sqlite(str(self._db_path), timeout=_SQLITE_BUSY_TIMEOUT_SEC, check_same_thread=False)
                # ORDER MATTERS (measured): auto_vacuum must be set before
                # the first write materialises the DB header, or it freezes
                # at NONE. Set it first.
                try:
                    self._conn.execute("PRAGMA auto_vacuum=INCREMENTAL")
                except sqlite3.Error:
                    pass
                # Legacy isolation may open an implicit transaction
                # for the pragma above; PRAGMA synchronous then dies
                # "Safety level may not be changed inside a
                # transaction" and reopen self-heal fails closed.
                with contextlib.suppress(Exception):
                    self._conn.commit()
                # NOTE: PRAGMA journal_mode cannot be changed from inside a
                # transaction, so it must stay above the BEGIN IMMEDIATE
                # below. Charter decision 2 (base): never WAL -- WAL mmaps
                # -shm and dies SIGBUS under quota; apply_no_mmap moves the
                # store to DELETE (rollback journal, no sidecar files) and
                # verifies the mode by reading it back.
                apply_no_mmap(self._conn)
                # Wired through the durability helper (it used to be dead
                # code -- built and never called), so the level is
                # validated and the applied value is observable.
                configure_audit_durability(self._conn, _synchronous_level())
                self._conn.execute("BEGIN IMMEDIATE")
                self._apply_schema()
                break
            except sqlite3.DatabaseError as exc:
                # DatabaseError, not just OperationalError: CORRUPT (11) and
                # NOTADB (26) arrive as plain DatabaseError and previously
                # escaped every disposition path. Classification is by
                # primary code (extended codes like 778/1546 masked).
                code = _primary_sqlite_code(exc)
                if code in _CORRUPTION_SQLITE_CODES:
                    # No blind retry into a bad file; _open_with_recovery
                    # re-verifies with integrity_check before quarantining.
                    with contextlib.suppress(Exception):
                        if self._conn is not None:
                            self._conn.close()
                    self._conn = None
                    raise
                if code not in _TRANSIENT_SQLITE_CODES:
                    raise
                last = exc
                with contextlib.suppress(Exception):
                    if self._conn is not None:
                        self._conn.close()
                self._conn = None
                if attempt + 1 < _MAX_WRITE_ATTEMPTS:
                    time.sleep(
                        min(_WRITE_RETRY_BASE_SEC * (2 ** attempt),
                            _WRITE_RETRY_MAX_DELAY_SEC)
                    )
        else:
            raise last

        # Q3.5 (fencing): the single-writer lease lives in the audit DB itself,
        # so the fence check and the append are atomic on the same connection.
        self._lease = SqliteWriterLease(self._conn)
        self._unavailable_reason = None
        self._reopen_backoff_sec = _REOPEN_BACKOFF_BASE_SEC
        self._detect_auto_vacuum()
        if self._stats_index_state == "building":
            self._start_stats_index_build()

    def _start_stats_index_build(self) -> None:
        """Build the deferred stats index off the startup path.

        SQLite CREATE INDEX still holds the write lock for the build
        duration, so concurrent appends wait on busy_timeout (30s;
        measured build 11.5s @500k rows) -- but startup/ready no longer
        stall, and the state is visible in get_stats until ready.
        """
        if self._stats_index_thread is not None and \
                self._stats_index_thread.is_alive():
            return

        def _build():
            try:
                conn = connect_sqlite(
                    str(self._db_path), timeout=_SQLITE_BUSY_TIMEOUT_SEC)
                try:
                    conn.execute(
                        "CREATE INDEX IF NOT EXISTS idx_event_type_outcome "
                        "ON audit_events(event_type, outcome)")
                    conn.commit()
                finally:
                    conn.close()
                self._stats_index_state = "ready"
                self._stats_index_error = None
            except Exception as exc:  # surfaced, never silent
                self._stats_index_state = "failed"
                self._stats_index_error = str(exc)
                logger.error("deferred stats index build failed: %s", exc)

        self._stats_index_thread = threading.Thread(
            target=_build, name="audit-stats-index", daemon=True)
        self._stats_index_thread.start()

    def _wait_stats_index(self, timeout: float = 60.0) -> str:
        """Join the deferred build (tests/operators); returns state."""
        thread = self._stats_index_thread
        if thread is not None:
            thread.join(timeout)
        return self._stats_index_state

    def _detect_auto_vacuum(self) -> None:
        """Record whether this database can actually reclaim freed pages.

        A fresh database opened by the reordered pragmas above reports
        ``auto_vacuum == 2`` (INCREMENTAL). A legacy file created with the old
        "WAL first" order reports ``0`` and cannot be changed online: SQLite
        requires a full ``VACUUM`` to rewrite the header. Such a store is
        marked pending and migrated from the maintenance path, never here.
        """
        mode = self._read_auto_vacuum()
        if mode == _AUTO_VACUUM_INCREMENTAL:
            self._auto_vacuum_pending = False
            return
        self._auto_vacuum_pending = True
        # The VACUUM itself is deferred until reclamation is actually needed
        # (a prune or an existing freelist): rewriting a large legacy file on
        # the open path would delay startup for nothing.
        self._auto_vacuum_next_attempt = 0.0

    def _read_auto_vacuum(self, conn=None) -> int:
        """Return the current ``PRAGMA auto_vacuum`` mode (0 if unreadable)."""
        conn = conn if conn is not None else self._conn
        try:
            row = conn.execute("PRAGMA auto_vacuum").fetchone()
            return int(row[0]) if row else _AUTO_VACUUM_NONE
        except sqlite3.Error:
            return _AUTO_VACUUM_NONE

    def _apply_schema(self) -> None:
        """Create/migrate the schema inside the transaction opened by _init_db."""
        try:
            # Deferred stats index: building idx_event_type_outcome inline
            # on a large legacy chain stalls startup for seconds-to-tens
            # of seconds (J v8 measured). When the index is missing and
            # the DB file is large, skip it here and build it on a
            # background thread after open; get_stats stays correct
            # meanwhile (full scan, slower probe) and reports
            # stats_index="building". Small/fresh DBs build inline.
            # JARVIS_AUDIT_LAZY_INDEX=0 restores always-inline.
            defer_stats_index = False
            if env_flag("JARVIS_AUDIT_LAZY_INDEX"):
                exists = self._conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='index' "
                    "AND name='idx_event_type_outcome'").fetchone()
                if exists is None:
                    min_bytes = _env_int(
                        "JARVIS_AUDIT_LAZY_INDEX_MIN_BYTES",
                        32 * 1024 * 1024, minimum=0)
                    try:
                        defer_stats_index = (
                            os.path.getsize(self._db_path) >= min_bytes)
                    except OSError:
                        defer_stats_index = False
            self._stats_index_state = (
                "building" if defer_stats_index else "ready")
            # executescript() implicitly commits, so the schema is applied as
            # individual statements inside the transaction instead.
            for statement in _SCHEMA_STATEMENTS:
                if defer_stats_index and "idx_event_type_outcome" in statement:
                    continue
                self._conn.execute(statement)

            # Migration for legacy databases created before the seq column
            columns = [row[1] for row in
                       self._conn.execute("PRAGMA table_info(audit_events)").fetchall()]
            if "seq" not in columns:
                self._conn.execute(
                    "ALTER TABLE audit_events ADD COLUMN seq INTEGER NOT NULL DEFAULT 0"
                )
                # Backfill seq in insertion order for existing rows
                legacy_rows = self._conn.execute(
                    "SELECT event_id FROM audit_events ORDER BY rowid"
                ).fetchall()
                for index, row in enumerate(legacy_rows, start=1):
                    self._conn.execute(
                        "UPDATE audit_events SET seq = ? WHERE event_id = ?",
                        (index, row[0]),
                    )
            # Ensure the seq index exists. This must run AFTER the seq column is
            # guaranteed to exist (either fresh schema or migrated legacy schema),
            # otherwise SQLite raises "no such column: seq".
            # C2/UNIQUE(seq): a database-level backstop against a duplicate or
            # skipped sequence number -- the hash chain's monotonic seq is the
            # audit-order axis, so a duplicate seq would silently merge two
            # events and a gap would break the prev_hash chain. The unique index
            # is additive: it refuses to open a store whose seq is not already
            # strictly unique (fail-closed), which is exactly what we want.
            self._conn.execute("DROP INDEX IF EXISTS idx_seq")
            self._conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS uidx_seq ON audit_events(seq)"
            )
            # PHASE 3.6 / A5: bring a legacy table forward. Every row that
            # predates the column was hashed with SHA-256, so the column
            # default is factually correct for them -- this only records what
            # was already true, it does not reinterpret any hash.
            if "hash_alg" not in columns:
                self._conn.execute(
                    "ALTER TABLE audit_events ADD COLUMN hash_alg TEXT NOT NULL "
                    "DEFAULT 'sha256'"
                )
            # C2: cumulative link hash, additive and NULLable so a legacy
            # database keeps verifying until it is backfilled.
            if "link_hash" not in columns:
                self._conn.execute(
                    "ALTER TABLE audit_events ADD COLUMN link_hash TEXT"
                )
                columns.append("link_hash")
            cs_columns = [row[1] for row in self._conn.execute(
                "PRAGMA table_info(chain_state)").fetchall()]
            if "last_link_hash" not in cs_columns:
                self._conn.execute(
                    "ALTER TABLE chain_state ADD COLUMN last_link_hash TEXT")
            _verification.create_tables(self._conn)
            # Seed the chain_state anchor for pre-existing data so integrity
            # verification covers it.
            #
            # INSERT OR IGNORE (not a plain INSERT): this read-then-insert pair
            # runs on every process that opens the store, and it is NOT atomic
            # on its own -- two processes can both observe "no anchor yet" and
            # both try to insert id=1, which raises
            # "UNIQUE constraint failed: chain_state.id" (observed 1/12 rounds
            # with 6 concurrent processes). Losing that race is benign: the row
            # is already correct.
            state = self._conn.execute(
                "SELECT last_seq FROM chain_state WHERE id = 1"
            ).fetchone()
            if state is None:
                last = self._conn.execute(
                    "SELECT seq, event_hash FROM audit_events ORDER BY seq DESC LIMIT 1"
                ).fetchone()
                if last:
                    self._insert_chain_anchor(last[0], last[1])
            # #99 — additive migration of the single-writer lease to the
            # writer-identity model (ADR-audit-writer-lease-identity §4.2/§6.1).
            # New columns are NULL-tolerant and only consulted when non-NULL, so a
            # legacy 5-column row keeps working exactly as before (pid mode). The
            # migration runs inside this BEGIN IMMEDIATE, not as a second
            # unguarded ALTER (Gen-2 ADR finding #8).
            _lease_cols = [r[1] for r in self._conn.execute(
                "PRAGMA table_info(writer_lease)").fetchall()]
            _lease_alters = [
                ("writer_id",
                 "ALTER TABLE writer_lease ADD COLUMN writer_id TEXT"),
                ("writer_epoch",
                 "ALTER TABLE writer_lease ADD COLUMN writer_epoch "
                 "INTEGER NOT NULL DEFAULT 0"),
                ("boot_gen",
                 "ALTER TABLE writer_lease ADD COLUMN boot_gen INTEGER"),
                ("released_at",
                 "ALTER TABLE writer_lease ADD COLUMN released_at REAL"),
            ]
            for _col, _stmt in _lease_alters:
                if _col not in _lease_cols:
                    self._conn.execute(_stmt)
            self._conn.commit()
        except Exception:
            if self._conn is not None:
                with contextlib.suppress(Exception):
                    self._conn.rollback()
            raise

    # ------------------------------------------------------------------ #
    # Q3.5 — single-writer fencing helpers
    # ------------------------------------------------------------------ #
    def _lease_owner(self) -> str:
        """Stable owner id for this store instance's writer lease."""
        return f"audit-store:{os.getpid()}"

    def _insert_chain_anchor(self, last_seq: int, last_hash: Optional[str]) -> None:
        """Write the chain_state anchor, tolerating a peer that got there first.

        INSERT OR IGNORE (never a plain INSERT): this is the tail of a
        read-then-write pair that every process performs when it opens the
        store. Two processes can both read "no anchor yet" and both try to
        write id=1 -- observed once in 12 runs with 6 concurrent processes as
        "UNIQUE constraint failed: chain_state.id". Losing that race is
        harmless: the row a peer wrote is already correct.
        """
        self._conn.execute(
            "INSERT OR IGNORE INTO chain_state (id, last_seq, last_hash) "
            "VALUES (1, ?, ?)",
            (last_seq, last_hash),
        )

    def _close_conn_quietly(self):
        """Close and forget the current handle; returns the old handle.

        After this, ``self._conn is None`` -- the store never carries a
        closed connection object (the closed-handle singleton was the
        2026-12-23 permanent-degraded mechanism).
        """
        old = self._conn
        if old is not None:
            with contextlib.suppress(Exception):
                old.rollback()
            with contextlib.suppress(Exception):
                old.close()
        self._conn = None
        self._writer_token = None
        return old

    def _set_unavailable(self, reason: str) -> None:
        """Enter the unavailable sentinel state with reopen backoff."""
        self._conn = None
        self._unavailable_reason = reason
        self._reopen_not_before = time.time() + self._reopen_backoff_sec
        self._reopen_backoff_sec = min(
            self._reopen_backoff_sec * 2, _REOPEN_BACKOFF_MAX_SEC)
        logger.error("audit store unavailable: %s", reason)

    def _ensure_connection(self) -> None:
        """Guarantee a live connection or raise AuditUnavailableError.

        This is the self-heal gate every entry point passes: after a failed
        quarantine/reopen the store retries opening once the backoff window
        passes, so a disk that recovers brings audit back without a process
        restart.
        """
        if self._conn is not None:
            return
        if time.time() < self._reopen_not_before:
            raise AuditUnavailableError(
                f"audit store unavailable ({self._unavailable_reason}); "
                f"reopen retry after backoff db={self._db_path}")
        try:
            self._open_with_recovery()
        except AuditUnavailableError:
            raise
        except Exception as exc:
            self._set_unavailable(f"reopen failed: {exc}")
            raise AuditUnavailableError(
                f"audit store unavailable: reopen failed ({exc}) "
                f"db={self._db_path}") from exc

    def _reopen(self) -> None:
        """Drop the connection and establish a fresh one (fence follows).

        Needed because a SQLITE_READONLY fault poisons the *connection*, not
        the statement: retrying on the same handle keeps failing (measured),
        while a new handle succeeds. On failure the store enters the
        unavailable sentinel (``_conn is None`` + backoff) instead of
        keeping the closed handle.
        """
        old = self._close_conn_quietly()
        try:
            self._open_with_recovery()
        except Exception as exc:
            self._set_unavailable(f"reopen failed: {exc}")
            raise
        self._follow_fence_connection(old)

    def _pending_segment_anchor(self) -> Optional[Dict[str, Any]]:
        """Segment info when quarantine evidence remains (tombstone
        and/or quarantine directory). Restarting into a silent genesis
        chain would fake a green ready over a broken chain, so the new
        DB anchors past the quarantined tail instead.

        Marker JSON is NOT trusted on its own (2026-12-24 probe: a
        tombstone edited to tail_seq=1 anchored a segment at seq 2
        over a quarantined tail of 5 -- seq reuse/fork). The tail is
        taken from the quarantined DB file itself (max over every
        quarantine directory, so a planted newer empty directory
        cannot hide an older real one). Marker tails count only when
        the quarantined DB tail is unreadable AND the tombstone and
        the in-directory QUARANTINE.json agree exactly; any
        disagreement is gap_unknown (epoch anchor), never a low
        anchor.
        """
        tombstone_path = self._db_path + ".quarantined.json"
        parent = os.path.dirname(os.path.abspath(self._db_path))
        prefix = os.path.basename(self._db_path) + ".quarantine-"
        qdirs = []
        with contextlib.suppress(OSError):
            qdirs = sorted(
                os.path.join(parent, name)
                for name in os.listdir(parent)
                if name.startswith(prefix)
                and os.path.isdir(os.path.join(parent, name)))
        if not qdirs and not os.path.exists(tombstone_path):
            return None

        def _marker_tail(path):
            try:
                marker = load_json_file(path)
                reason = marker.get("reason") or {}
                if not isinstance(reason, dict):
                    return None
                seq = reason.get("tail_seq")
                if not isinstance(seq, int) or isinstance(seq, bool) \
                        or seq < 0:
                    return None
                return (seq, reason.get("tail_hash"),
                        reason.get("tail_link_hash"))
            except Exception:
                return None

        # Strongest evidence: the quarantined DB files themselves.
        best = None
        for qdir in qdirs:
            probe = _probe_db_file(
                os.path.join(qdir, os.path.basename(self._db_path)),
                immutable=True)
            seq = probe.get("tail_seq")
            if isinstance(seq, int) and not isinstance(seq, bool) \
                    and seq >= 0 and (best is None or seq > best[0]):
                best = (seq, probe.get("tail_hash"),
                        probe.get("tail_link_hash"), qdir)
        if best is not None:
            tail_seq, tail_hash, tail_link, quarantine_dir = best
            return {
                "kind": "segment_after_quarantine",
                "quarantine_dir": quarantine_dir,
                "tail_seq": tail_seq,
                "tail_hash": tail_hash,
                "tail_link_hash": tail_link,
                "gap_unknown": False,
                "restored_from": None,
            }
        # Quarantined tail unreadable: markers count only in exact
        # agreement (tombstone + QUARANTINE.json of a real directory).
        tomb_tail = _marker_tail(tombstone_path)
        if tomb_tail is not None:
            for qdir in qdirs:
                inner = _marker_tail(
                    os.path.join(qdir, "QUARANTINE.json"))
                if inner is not None and inner == tomb_tail:
                    return {
                        "kind": "segment_after_quarantine",
                        "quarantine_dir": qdir,
                        "tail_seq": tomb_tail[0],
                        "tail_hash": tomb_tail[1],
                        "tail_link_hash": tomb_tail[2],
                        "gap_unknown": False,
                        "restored_from": None,
                    }
        return {
            "kind": "segment_after_quarantine",
            "quarantine_dir": qdirs[-1] if qdirs else None,
            "tail_seq": None,
            "tail_hash": None,
            "tail_link_hash": None,
            "gap_unknown": True,
            "restored_from": None,
        }

    def _segment_marker_in_db(self) -> Optional[Dict[str, Any]]:
        """Segment evidence carried inside the live DB itself.

        Deleting the tombstone + quarantine directory must not turn
        a post-quarantine segment back into a fake-green available
        chain (2026-12-24 probe): the segment-gap marker event (and
        a QUARANTINED retention-floor hash) are in-DB evidence.
        """
        if self._conn is None:
            return None
        try:
            row = self._conn.execute(
                "SELECT seq, details FROM audit_events "
                "WHERE event_type = 'state_change' "
                "AND principal_id = 'audit-store' "
                "AND details LIKE '%audit_segment_gap%' "
                "ORDER BY seq DESC LIMIT 1").fetchone()
            floor_hash = None
            with contextlib.suppress(sqlite3.Error):
                frow = self._conn.execute(
                    "SELECT pruned_through_hash FROM retention_state "
                    "WHERE id = 1").fetchone()
                floor_hash = frow[0] if frow else None
        except sqlite3.Error:
            return None
        if row is None and not (
                isinstance(floor_hash, str)
                and floor_hash.startswith("QUARANTINED:")):
            return None
        seg: Dict[str, Any] = {
            "kind": "segment_after_quarantine",
            "quarantine_dir": None,
            "tail_seq": None,
            "tail_hash": None,
            "tail_link_hash": None,
            "gap_unknown": True,
            "restored_from": None,
            "marker_in_db": True,
        }
        if row is not None:
            with contextlib.suppress(Exception):
                details = json.loads(row[1] or "{}")
                gap = details.get("audit_segment_gap") or {}
                if isinstance(gap, dict):
                    for key in ("kind", "quarantine_dir", "tail_seq",
                                "tail_hash", "anchor_seq", "gap_unknown",
                                "restored_from", "backup_tail_seq"):
                        if gap.get(key) is not None:
                            seg[key] = gap[key]
        return seg

    def _anchor_segment(self, seg: Dict[str, Any]) -> None:
        """Anchor a fresh segment DB past the quarantined tail.

        Reuses the retention-floor mechanism (the existing prefix-anchor
        authority): retention_state records everything up to the anchor as
        the pruned/quarantined prefix and chain_state points at the same
        tail, so the next append gets seq=tail+1 with prev=tail hash --
        seq is never reused, the chain never forks, and verification anchors
        at the floor exactly as it does after retention pruning. When the
        quarantined tail is unreadable, a timestamp-epoch anchor with an
        explicit QUARANTINED tombstone hash marks the gap as unknown
        instead of fabricating a genesis (recovery.py I3: no second
        genesis, separate anchor, no seq reuse).
        """
        if seg.get("tail_seq") is not None:
            base_seq = int(seg["tail_seq"])
            base_hash = seg.get("tail_hash")
            base_link = seg.get("tail_link_hash")
        else:
            base_seq = int(time.time() * 1000)
            base_hash = (
                f"QUARANTINED:{seg.get('quarantine_dir')}:unknown-tail")
            base_link = None
            seg["gap_unknown"] = True
        seg["anchor_seq"] = base_seq
        seg["anchor_hash"] = base_hash
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            self._conn.execute(
                "INSERT INTO retention_state (id, pruned_through_seq, "
                "pruned_through_hash, pruned_through_link_hash, "
                "pruned_events, pruned_at) VALUES (1, ?, ?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET "
                "pruned_through_seq = excluded.pruned_through_seq, "
                "pruned_through_hash = excluded.pruned_through_hash, "
                "pruned_through_link_hash = "
                "excluded.pruned_through_link_hash, "
                "pruned_events = excluded.pruned_events, "
                "pruned_at = excluded.pruned_at",
                (base_seq, base_hash, base_link, base_seq, time.time()))
            self._conn.execute(
                "INSERT INTO chain_state (id, last_seq, last_hash, "
                "last_link_hash) VALUES (1, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET "
                "last_seq = excluded.last_seq, "
                "last_hash = excluded.last_hash, "
                "last_link_hash = excluded.last_link_hash",
                (base_seq, base_hash, base_link))
            self._conn.commit()
        except Exception:
            with contextlib.suppress(Exception):
                self._conn.rollback()
            raise
        # The segment floor is a retention floor like any other: witness it
        # outside the DB so this segment cannot later be swapped for a
        # genesis chain without detection.
        self._append_retention_anchor(
            "segment_anchor", base_seq, base_hash, base_link,
            base_seq, base_hash)

    def _append_segment_marker(self, seg: Dict[str, Any]) -> None:
        """Write the explicit gap/segment marker as the segment's first
        event. Failure does not undo recovery (the retention anchor and
        tombstone already mark the gap); it is recorded as marker_pending."""
        try:
            self._log_event_locked(
                AuditEventType.STATE_CHANGE, "audit-store", AuditScope.L0,
                "success",
                {"audit_segment_gap": {
                    k: seg.get(k) for k in (
                        "kind", "quarantine_dir", "tail_seq", "tail_hash",
                        "anchor_seq", "gap_unknown", "restored_from",
                        "backup_tail_seq", "stale_backup_not_restored",
                        "trigger")}},
                None)
        except Exception:  # noqa: BLE001 - recovery already landed
            seg["marker_pending"] = True
            logger.warning(
                "audit segment marker append failed (gap still anchored) "
                "db=%s quarantine=%s", self._db_path,
                seg.get("quarantine_dir"), exc_info=True)

    def _open_with_recovery(self) -> None:
        """Open the DB, recovering from confirmed corruption / quarantine.

        Outcomes: live connection on the original file; live connection on
        a verified restored backup; live connection on a new segment
        anchored past the quarantined tail; or a raised clear error with
        the unavailable sentinel set. Never a closed connection.
        """
        if not os.path.exists(self._db_path):
            # Serialize segment creation across processes: two openers
            # must not both anchor+mark (or quarantine each other's
            # fresh segment). The loser rechecks and adopts.
            with self._recovery_lock():
                if not os.path.exists(self._db_path):
                    seg = self._pending_segment_anchor()
                    if seg is not None:
                        self._init_db()
                        self._anchor_segment(seg)
                        self._segmented_info = seg
                        self._last_quarantine_dir = seg.get(
                            "quarantine_dir")
                        self._append_segment_marker(seg)
                        return
        try:
            self._init_db()
        except sqlite3.DatabaseError as exc:
            if _primary_sqlite_code(exc) in _CORRUPTION_SQLITE_CODES:
                try:
                    self._recover_from_corruption(
                        _primary_sqlite_code(exc), exc)
                except AuditIOError:
                    # A peer process may have recovered while we
                    # waited on the recovery lock: the file we
                    # reported corrupt is now a healthy segment.
                    # Adopt it instead of crash-looping the opener;
                    # without segment evidence the IOError stands.
                    seg = (self._pending_segment_anchor()
                           or self._segment_marker_in_db())
                    if seg is None or self._conn is None:
                        raise
                    self._segmented_info = seg
                    self._last_quarantine_dir = seg.get("quarantine_dir")
                return
            raise
        if self._segmented_info is None:
            # A tombstone beside a live DB means this chain is a segment /
            # restored backup from an earlier quarantine: keep reporting
            # segmented instead of fake-green after a restart. The
            # in-DB marker covers tombstone/quarantine deletion.
            seg = (self._pending_segment_anchor()
                   or self._segment_marker_in_db())
            if seg is not None:
                self._segmented_info = seg
                self._last_quarantine_dir = seg.get("quarantine_dir")

    @contextlib.contextmanager
    def _recovery_lock(self):
        """Cross-process recovery serialization (one quarantine /
        segment creation at a time; peers re-probe and adopt)."""
        try:
            with exclusive_file_lock(
                    self._db_path + ".recovery.lock", timeout=60,
                    description="audit recovery"):
                yield
        except TimeoutError as exc:
            self._set_unavailable(f"recovery lock timeout: {exc}")
            raise AuditUnavailableError(
                f"audit store unavailable: recovery lock timeout "
                f"db={self._db_path}") from exc

    def _recover_from_corruption(
            self, code: int, exc: Optional[BaseException]
    ) -> Dict[str, Any]:
        """Disposition for a corruption report. Quarantine ONLY on
        integrity_check confirmation; every exit leaves a live connection
        or the unavailable sentinel, never a closed handle.

        Serialized cross-process: without the recovery lock two
        openers both quarantined (same-ms directory collision /
        quarantining the peer's fresh segment) -- 2026-12-24 probe.
        The loser re-probes inside the lock and finds the recovered
        segment instead of moving evidence again.
        """
        with self._recovery_lock():
            return self._recover_from_corruption_locked(code, exc)

    def _recover_from_corruption_locked(
            self, code: int, exc: Optional[BaseException]
    ) -> Dict[str, Any]:
        if self._recovering:
            self._set_unavailable(
                "corruption reported during corruption recovery")
            raise AuditUnavailableError(
                f"audit store unavailable: nested corruption recovery "
                f"db={self._db_path}")
        self._recovering = True
        try:
            old_conn = self._close_conn_quietly()
            probe = _probe_db_file(self._db_path)
            label = _SQLITE_CODE_NAMES.get(code, f"sqlite-code-{code}")
            reason = {
                "trigger": label,
                "trigger_code": code,
                "extended_code": getattr(
                    exc, "sqlite_errorcode", None) if exc else None,
                "error": str(exc) if exc else None,
                "integrity_check": probe.get("integrity"),
                "probe_status": probe.get("status"),
                "tail_seq": probe.get("tail_seq"),
                "tail_hash": probe.get("tail_hash"),
                "tail_link_hash": probe.get("tail_link_hash"),
            }
            if probe["status"] != "corrupt":
                # NOT confirmed (healthy file, or the probe itself hit a
                # transient I/O fault): evidence stays exactly where it is.
                try:
                    self._init_db()
                except Exception as reopen_exc:
                    self._set_unavailable(
                        f"reopen after unconfirmed {label} failed: "
                        f"{reopen_exc}")
                    raise AuditUnavailableError(
                        f"audit store unavailable: reopen after "
                        f"unconfirmed {label} failed ({reopen_exc}) "
                        f"db={self._db_path}") from reopen_exc
                self._follow_fence_connection(old_conn)
                raise AuditIOError(
                    f"audit corruption report ({label}) NOT confirmed by "
                    f"integrity_check (probe={probe['status']}); evidence "
                    f"was NOT quarantined and the store reopened on the "
                    f"original file. The triggering write was NOT applied. "
                    f"db={self._db_path}") from exc
            # Confirmed corruption. A backup is live-restored only when
            # the full snapshot verification passes (integrity + tail
            # reconciliation -- integrity alone restored empty /
            # other-schema / forged-tail files, 2026-12-24 probe) AND
            # it provably does not rewind seq past the quarantined
            # tail. An UNKNOWN quarantined tail cannot prove
            # non-rewind: restoring an older backup would reuse seq
            # that exist in quarantine and fork the chain, so the
            # store segments (epoch anchor) and preserves the backup
            # instead.
            backup_probe = (
                _verify_backup_snapshot(self._backup_path)
                if self._backup_path
                else {"status": "missing", "verified": False})
            q_tail = probe.get("tail_seq")
            b_tail = backup_probe.get("tail_seq")
            # Seq non-rewind is not continuity: a forked chain can have
            # a higher tail. When the quarantined tail hash is known,
            # the backup must contain that exact event (None = pruned
            # below the backup floor, unproven either way; the seq
            # bound plus chain verification still applies).
            continuity = (
                _snapshot_contains(
                    self._backup_path, q_tail, probe.get("tail_hash"))
                if self._backup_path and q_tail else None)
            restore = parse_bool(backup_probe.get("verified")) and (
                q_tail is not None and b_tail is not None
                and b_tail >= q_tail and continuity is not False)
            stale_backup = (
                parse_bool(backup_probe.get("verified")) and not restore)
            try:
                info = _quarantine_and_maybe_restore(
                    self._db_path, reason=reason,
                    backup_path=self._backup_path,
                    restore_backup=restore,
                    restore_min_tail_seq=q_tail,
                    restore_anchor_hash=probe.get("tail_hash"))
            except OSError as qexc:
                self._set_unavailable(f"quarantine failed: {qexc}")
                raise AuditUnavailableError(
                    f"audit store unavailable: confirmed corruption "
                    f"({label}) but quarantine failed ({qexc}); evidence "
                    f"left in place db={self._db_path}") from qexc
            self._last_quarantine_dir = info.get("quarantine_dir")
            seg: Dict[str, Any] = {
                "kind": ("restored_from_backup" if info.get("restored_from")
                         else "segment_after_quarantine"),
                "quarantine_dir": info.get("quarantine_dir"),
                "trigger": label,
                "tail_seq": q_tail,
                "tail_hash": probe.get("tail_hash"),
                "tail_link_hash": probe.get("tail_link_hash"),
                "backup_tail_seq": b_tail,
                "restored_from": info.get("restored_from"),
                "stale_backup_not_restored": (
                    self._backup_path if stale_backup else None),
                "gap_unknown": q_tail is None,
            }
            try:
                self._init_db()
                if not info.get("restored_from"):
                    self._anchor_segment(seg)
                self._segmented_info = seg
            except Exception as reopen_exc:
                self._set_unavailable(
                    f"quarantined to {info.get('quarantine_dir')} but "
                    f"reopen failed: {reopen_exc}")
                raise AuditUnavailableError(
                    f"audit store unavailable: confirmed corruption "
                    f"({label}) quarantined under "
                    f"{info.get('quarantine_dir')!r} but reopen failed "
                    f"({reopen_exc}) db={self._db_path}") from reopen_exc
            self._follow_fence_connection(old_conn)
            self._append_segment_marker(seg)
            if self._conn is None:
                raise AuditUnavailableError(
                    f"audit store unavailable: {self._unavailable_reason} "
                    f"db={self._db_path}")
            info["segment"] = seg
            return info
        finally:
            self._recovering = False

    def _handle_storage_corruption(
            self, code: int, exc: Optional[BaseException] = None) -> None:
        """Write-path disposition: recover, then fail the triggering write
        closed with AuditCorruptionError (it was NOT applied, NOT retried).
        Unconfirmed reports surface as AuditIOError from recovery."""
        info = self._recover_from_corruption(code, exc)
        seg = info.get("segment") or {}
        raise AuditCorruptionError(
            f"audit store corruption confirmed "
            f"({_SQLITE_CODE_NAMES.get(code, code)}) on {self._db_path}. "
            f"The faulty files were quarantined (NOT deleted) under "
            f"{info.get('quarantine_dir')!r} for forensics; "
            f"restored_from_backup={info.get('restored_from')!r}; "
            f"segment_anchor_seq={seg.get('anchor_seq')!r}; "
            f"gap_unknown={seg.get('gap_unknown')!r}. The store is back "
            f"online on a live connection; the triggering write was NOT "
            f"applied and was NOT silently retried.") from exc

    def check_storage_health(self) -> bool:
        """Detect DB corruption WITHOUT writing an event.

        Transient I/O faults raise AuditIOError (never quarantine);
        confirmed corruption runs the same recovery state machine as the
        write path and then raises AuditCorruptionError, leaving a live
        connection behind.
        """
        self._ensure_connection()
        for healed in (False, True):
            try:
                rows = self._conn.execute(
                    "PRAGMA integrity_check(1)").fetchall()
                break
            except sqlite3.ProgrammingError as exc:
                if healed or not _is_closed_connection_error(exc):
                    raise
                self._reopen()  # closed-handle self-heal, once
            except sqlite3.DatabaseError as exc:
                code = _primary_sqlite_code(exc)
                if code in _CORRUPTION_SQLITE_CODES:
                    self._handle_storage_corruption(code, exc)
                if code in _TRANSIENT_SQLITE_CODES:
                    raise AuditIOError(
                        f"audit storage health check hit a transient I/O "
                        f"fault ({_SQLITE_CODE_NAMES.get(code, code)}); "
                        f"evidence NOT quarantined db={self._db_path}"
                    ) from exc
                raise
        if rows != [("ok",)]:
            self._handle_storage_corruption(
                _SQLITE_CORRUPT,
                sqlite3.DatabaseError(
                    f"PRAGMA integrity_check={rows!r}"))
        return True

    def _write_with_retry(self, attempt_fn, name=None, continuous_lock=False):
        """Run one write transaction under the storage-fault classification.

        TRANSIENT faults (BUSY/LOCKED/READONLY/IOERR/FULL -- quota EDQUOT
        surfaces as IOERR_WRITE 778) are retried with bounded backoff after
        rollback, then fail closed with a clear error; the file is never
        quarantined and the connection stays live, so the next write
        succeeds once the disk does. READONLY additionally reopens (the
        handle, not the statement, is poisoned).

        CORRUPTION faults (CORRUPT/NOTADB, plain DatabaseError -- not
        OperationalError) are not blind-retried: they go to
        _handle_storage_corruption, which quarantines ONLY after an
        integrity_check re-verification and always leaves a live
        connection (restored backup or anchored segment) or the
        unavailable sentinel.

        A closed-handle ProgrammingError self-heals: reopen once and retry
        the attempt once. Retry cannot duplicate evidence: the transaction
        is rolled back first, so a retry re-runs a transaction that
        provably committed nothing.

        LOCK HANDLING (F-05): the append lock is held for ONE attempt and
        its clean-up, then RELEASED during backoff sleep (continuous_lock
        callers keep it throughout).
        """
        # A write initiated after AUDIT_DB_PATH moved must land in the new
        # database; one already in flight must finish in the old one. The
        # rebind waits on _write_inflight, so count this whole call.
        self._rebind_to_env_if_changed()
        with self._rebind_cond:
            self._write_inflight += 1
        last: Optional[BaseException] = None
        label = name or getattr(attempt_fn, "__name__", "attempt")
        lock_held = False
        healed_closed = False
        attempt = 0
        try:
            if continuous_lock:
                self._lock.acquire()
                lock_held = True
            while attempt < _MAX_WRITE_ATTEMPTS:
                if not continuous_lock:
                    self._lock.acquire()
                    lock_held = True
                try:
                    self._ensure_connection()
                    _t0 = time.perf_counter()
                    try:
                        result = attempt_fn()
                    finally:
                        _record_lock_hold(time.perf_counter() - _t0, label)
                    return result
                except sqlite3.ProgrammingError as exc:
                    if healed_closed or not _is_closed_connection_error(exc):
                        raise
                    healed_closed = True
                    logger.warning(
                        "audit connection was closed; reopening once "
                        "db=%s", self._db_path)
                    self._reopen()
                    continue
                except sqlite3.DatabaseError as exc:
                    code = _primary_sqlite_code(exc)
                    if code in _CORRUPTION_SQLITE_CODES:
                        self._handle_storage_corruption(code, exc)
                    if code not in _TRANSIENT_SQLITE_CODES:
                        raise
                    last = exc
                    attempt += 1
                    # Clean-up WHILE the lock is held, so no other thread
                    # can touch self._conn mid-recovery.
                    if self._conn is not None:
                        with contextlib.suppress(Exception):
                            self._conn.rollback()
                    self._writer_token = None
                    if code == _SQLITE_READONLY:
                        with contextlib.suppress(Exception):
                            self._reopen()
                finally:
                    if lock_held and not continuous_lock:
                        self._lock.release()
                        lock_held = False
                if attempt < _MAX_WRITE_ATTEMPTS:
                    time.sleep(
                        min(_WRITE_RETRY_BASE_SEC * (2 ** (attempt - 1)),
                            _WRITE_RETRY_MAX_DELAY_SEC)
                    )
        finally:
            if lock_held:
                self._lock.release()
            with self._rebind_cond:
                self._write_inflight -= 1
                self._rebind_cond.notify_all()
        # Exhausted the retry budget: fail closed with a CLEAR error so
        # evidence is never silently dropped. Connection and file are
        # untouched -- space freeing up makes the next write succeed.
        code = _primary_sqlite_code(last)
        if code == _SQLITE_FULL:
            raise AuditDiskFullError(
                "audit store write failed: the database or its disk is "
                "full (SQLITE_FULL). No event was persisted, so the audit "
                "chain is incomplete and this failure is reported "
                f"fail-closed rather than silently dropping evidence. "
                f"db={self._db_path}"
            ) from last
        if code == _SQLITE_IOERR:
            raise AuditIOError(
                "audit store write failed: transient I/O error "
                "(SQLITE_IOERR, e.g. disk quota exceeded) persisted "
                "through bounded retries. No event was persisted; the "
                "database was NOT quarantined and the connection stays "
                f"open for the next write. db={self._db_path}"
            ) from last
        raise last

    def log_event(
        self,
        event_type: AuditEventType,
        principal_id: str,
        scope: AuditScope,
        outcome: str,
        details: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
    ) -> AuditEvent:
        """Log an audit event with hash-chain linkage.

        线程安全：审计 store 是全局单例，而 FastAPI 同步端点跑在线程池里，
        hash-chain 的 seq / prev_event_hash 必须串行推进，故整个写路径加锁。
        """
        # Bracket the request BEFORE taking the append lock: a thread waiting
        # behind a blocked writer is already "an audit write that has not
        # landed", which is exactly the backlog the health metric reports.
        self._rebind_to_env_if_changed()
        # 空/容器 principal（如未登录 actor、伪造 sovereignty 窗口的
        # bogus principal）不能让审计证据本身落不了盘：归一为
        # "unknown" 落链，原始归属仍在 details 里；outcome 同理。
        principal_id = _av.audit_principal_or_none(principal_id, 256) or "unknown"
        outcome = _av.token_or_none(outcome, 64) or "unknown"
        if correlation_id is not None:
            correlation_id = _av.token_or_none(correlation_id, 256)
        token = _begin_audit_write()
        try:
            # 来源（本机 / 局域网手机）由网关入口的中间件写进 ContextVar，
            # 这里在落盘前合并。调用方显式给的字段优先，不被覆盖。
            merged = details
            try:
                from ...common.request_context import origin_details

                merged = {**origin_details(), **(details or {})}
            except Exception:  # noqa: BLE001 - 审计不能因为来源标注失败而丢事件
                merged = details
            event = self._append_event(
                event_type, principal_id, scope, outcome, merged, correlation_id
            )
        except BaseException as exc:
            _end_audit_write(token, False, exc)
            raise
        else:
            _end_audit_write(token, True)
            self._maybe_prune()
            return event

    def _append_event(
        self,
        event_type: AuditEventType,
        principal_id: str,
        scope: AuditScope,
        outcome: str,
        details: Optional[Dict[str, Any]],
        correlation_id: Optional[str],
    ) -> AuditEvent:
        """Append one event, group-committing with concurrent callers.

        The direct single-append path is kept for the opt-out env and for
        a re-entrant call from the group-commit leader thread itself
        (which must never wait on its own batch).
        """
        if not self._gc_enabled or getattr(self._gc_local, "leader", False):
            return self._log_event_locked(
                event_type, principal_id, scope, outcome, details,
                correlation_id)
        event = AuditEvent(
            event_id=uuid.uuid4().hex,
            event_type=event_type,
            principal_id=principal_id,
            scope=scope,
            timestamp=time.time(),
            correlation_id=correlation_id or uuid.uuid4().hex,
            outcome=outcome,
            details=_redact_details(details or {}),
        )
        item: Dict[str, Any] = {
            "event": event, "done": threading.Event(), "error": None}
        with self._gc_cond:
            self._gc_queue.append(item)
            self._gc_cond.notify_all()
            if self._gc_leader_active:
                leader = False
            else:
                self._gc_leader_active = True
                leader = True
        if leader:
            self._gc_run_leader()
        item["done"].wait()
        if item["error"] is not None:
            raise item["error"]
        return event

    def _gc_run_leader(self) -> None:
        """Drain the group-commit queue batch by batch until it is empty.

        Runs in the first caller's thread. Each batch is ONE
        ``_log_event_batch_locked`` transaction (one lease, one commit,
        one fsync set) no matter how many callers queued during the
        previous commit -- that queue-drain is the whole point: under
        load the lock was held by a stream of single appends and every
        waiter paid a full commit serially.
        """
        self._gc_local.leader = True
        try:
            while True:
                # Brief collection window so near-simultaneous arrivals
                # share the first commit; waiters that queued during the
                # previous commit are already here and skip the wait.
                if self._gc_window_sec > 0:
                    deadline = time.perf_counter() + self._gc_window_sec
                    with self._gc_cond:
                        while len(self._gc_queue) < self._gc_max_batch:
                            remaining = deadline - time.perf_counter()
                            if remaining <= 0:
                                break
                            self._gc_cond.wait(timeout=remaining)
                with self._gc_cond:
                    batch = self._gc_queue[: self._gc_max_batch]
                    del self._gc_queue[: len(batch)]
                if not batch:
                    with self._gc_cond:
                        self._gc_leader_active = False
                        self._gc_cond.notify_all()
                    return
                # _gc_leader_active stays True across the commit: arrivals
                # during it must queue behind THIS batch, never become a
                # second leader whose batch could commit first and invert
                # enqueue order.
                error: Optional[BaseException] = None
                try:
                    self._log_event_batch_locked(
                        [it["event"] for it in batch], name="group_commit",
                        # Callers arrived via log_event; the durable failure
                        # alert must say so, not "log_event_batch" -- group
                        # commit is a transport detail, semantics unchanged.
                        kind="log_event",
                        # Every caller in the batch fails with this
                        # transaction, and each caller gets its OWN
                        # durable alert line (one descriptor per queued
                        # log_event request), so the loss stays
                        # traceable per caller/event after process death.
                        callers=[self._alert_caller([it["event"]])
                                 for it in batch])
                except BaseException as exc:  # noqa: BLE001 - fan out below
                    error = exc
                for it in batch:
                    it["error"] = error
                    it["done"].set()
                with self._gc_cond:
                    if not self._gc_queue:
                        self._gc_leader_active = False
                        self._gc_cond.notify_all()
                        return
                # Queue non-empty (or this batch failed): stay leader and
                # drain the next batch; a failed batch's error is NOT
                # inherited by the next batch's callers.
        finally:
            self._gc_local.leader = False
            stranded_failed: list = []
            with self._gc_cond:
                # Never strand waiters: if we exit with a queue and no
                # leader (exception path), hand leadership to a waiter by
                # re-running the drain here is impossible (we are leaving),
                # so wake everyone with an error instead of hanging.
                if self._gc_queue and not self._gc_leader_active:
                    stranded, self._gc_queue = self._gc_queue, []
                    newly_failed = []
                    for it in stranded:
                        if it["error"] is None:
                            it["error"] = RuntimeError(
                                "audit group-commit leader exited")
                            newly_failed.append(it)
                        it["done"].set()
                    stranded_failed = newly_failed
            if stranded_failed:
                # These callers fail without a transaction ever running,
                # so no _log_event_batch_locked failure path records
                # them: without this, their loss would be in-memory
                # only (health via log_event) with no durable
                # per-caller alert. Items that already carried an
                # error were recorded by their own batch -- never twice.
                # Recorded outside _gc_cond: alert file IO must not
                # block enqueueing callers behind the queue lock.
                record_audit_failure(
                    self._db_path, kind="log_event",
                    error=stranded_failed[0]["error"],
                    callers=[self._alert_caller([it["event"]])
                             for it in stranded_failed],
                    events=len(stranded_failed))

    def _log_event_locked(
        self,
        event_type: AuditEventType,
        principal_id: str,
        scope: AuditScope,
        outcome: str,
        details: Optional[Dict[str, Any]],
        correlation_id: Optional[str],
    ) -> AuditEvent:
        try:
            return self._write_with_retry(
                lambda: self._attempt_log_event(
                    event_type, principal_id, scope, outcome, details, correlation_id
                ),
                name="_attempt_log_event",
            )
        except Exception as exc:
            # CRIT-1C / D17 (Layer 1): do NOT swallow silently. Record the
            # failure so operators can observe "Evidence=missing" via
            # audit_stats() / /v1/ready, then re-raise so the *caller's* own
            # policy (allow-and-swallow for LOW, or block for critical) decides.
            # One caller, one alert line. The event object is built inside
            # the attempt, so the descriptor is built from the request
            # parameters (no event_id on this path; correlation/principal/
            # type still trace the lost write). ``details`` never enters
            # the alert line.
            record_audit_failure(
                self._db_path, kind="log_event", error=exc, events=1,
                callers=[{
                    "event_ids": [],
                    "correlation_ids": [correlation_id] if correlation_id else [],
                    "principal_ids": [principal_id],
                    "event_types": [event_type.value],
                    "scopes": [scope.value],
                    "outcomes": [outcome],
                    "events": 1,
                }])
            raise

    @staticmethod
    def _alert_caller(events: List[AuditEvent]) -> Dict[str, Any]:
        """Per-caller descriptor for a durable failure-alert line.

        Carries only traceability metadata (ids/type/scope/outcome) --
        never ``details``, which is caller payload and stays out of the
        alert file even though the stored copy is redacted. Lists are
        de-duplicated in first-seen order; ``events`` keeps the true
        count even where a list collapses repeats.
        """
        def uniq(values: List[Any]) -> List[Any]:
            seen: set = set()
            out: List[Any] = []
            for value in values:
                if value is not None and value not in seen:
                    seen.add(value)
                    out.append(value)
            return out

        return {
            "event_ids": uniq([e.event_id for e in events]),
            "correlation_ids": uniq([e.correlation_id for e in events]),
            "principal_ids": uniq([e.principal_id for e in events]),
            "event_types": uniq([e.event_type.value for e in events]),
            "scopes": uniq([e.scope.value for e in events]),
            "outcomes": uniq([e.outcome for e in events]),
            "events": len(events),
        }

    def _append_hash_alg(self) -> str:
        """本次追加应使用的哈希算法（并在首次调用时判定能否生成密钥）。"""
        if self._keyed_history is None:
            try:
                row = self._conn.execute(
                    "SELECT 1 FROM audit_events WHERE hash_alg = ? LIMIT 1",
                    (_chain_key.HMAC_ALG,),
                ).fetchone()
                self._keyed_history = row is not None
            except sqlite3.Error:
                self._keyed_history = False
        alg = _chain_key.active_hash_alg(create=not self._keyed_history)
        if alg == _chain_key.HMAC_ALG:
            self._keyed_history = True
        return alg

    def _attempt_log_event(
        self,
        event_type: AuditEventType,
        principal_id: str,
        scope: AuditScope,
        outcome: str,
        details: Optional[Dict[str, Any]],
        correlation_id: Optional[str],
    ) -> AuditEvent:
        # 先决定本次追加用哪种哈希：生产默认带密钥（HMAC-SHA256）。密钥文件
        # 的首次生成要落盘，放在事务外做，避免在 BEGIN IMMEDIATE 里做文件 IO。
        hash_alg = self._append_hash_alg()
        if correlation_id is None:
            # Full width: 8 hex chars (32 bits) collide within any large
            # deployment, and a collision silently conflates unrelated events
            # in every correlation-based query.
            correlation_id = uuid.uuid4().hex

        timestamp = time.time()

        # U39 / ADR Option B: ONE atomic transaction for the whole
        # read-modify-write. Previously the SELECT of chain_state ran OUTSIDE
        # any transaction (only the INSERTs were implicitly wrapped), so two
        # writers could read the same last_seq and both append it -- the HC-01
        # fork (duplicate seq / broken joins). The process-lifetime lease used
        # to paper over that; now the transaction is the real guarantee and the
        # lease is an additional, explicit fence on top of it.
        try:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                # Q3.5 / #99 fencing, now genuinely atomic with the append: take
                # the lease INSIDE the write transaction. A competing process
                # blocks on SQLite's write lock instead of being told the evidence
                # channel is unavailable; a genuinely fenced writer (a newer live
                # owner) is still refused immediately. #99 passes the process
                # writer_id / boot_gen / my_last_token so the uuid identity model
                # (opt-in via JARVIS_AUDIT_LEASE_IDENTITY=uuid) can detect a
                # superseded token (FencedWriterError) and record forced
                # takeovers (writer_epoch).
                self._writer_token = self._lease.acquire_within(
                    owner=self._lease_owner(),
                    writer_id=_process_writer_id(),
                    boot_gen=_process_boot_gen(),
                    my_last_token=_get_last_token(),
                )
                _set_last_token(self._writer_token)
                require_writer_lease(self._lease, self._writer_token)

                # The chain_state anchor is the single source of truth for the
                # chain head: it assigns the next monotonic sequence number and
                # provides the previous event hash. Unlike timestamp ordering,
                # this is immune to clock granularity ties.
                state = self._conn.execute(
                    "SELECT last_seq, last_hash, last_link_hash "
                    "FROM chain_state WHERE id = 1"
                ).fetchone()
                if state:
                    last_seq, prev_hash = state[0], state[1]
                    prev_link = state[2] if len(state) > 2 else None
                else:
                    last_seq, prev_hash, prev_link = 0, None, None
                seq = last_seq + 1

                # Full 128-bit id, never a truncation. It used to be
                # str(uuid.uuid4())[:12] -- 48 bits, which by the birthday
                # bound collides with ~18% probability at 10^7 events. In the
                # batch path a collision is classified as a duplicate, so real
                # evidence would be dropped with no error at all.
                event_id = uuid.uuid4().hex
                event = AuditEvent(
                    event_id=event_id,
                    event_type=event_type,
                    principal_id=principal_id,
                    scope=scope,
                    timestamp=timestamp,
                    correlation_id=correlation_id,
                    outcome=outcome,
                    details=_redact_details(details or {}),
                    prev_event_hash=prev_hash,
                    hash_alg=hash_alg,
                )

                event.event_hash = event.compute_hash()
                # C2: cumulative commitment to the whole prefix. Computed and
                # stored in the SAME transaction as the event, so it can never
                # disagree with the row it summarises.
                event.link_hash = _verification.link_hash(
                    prev_link, event.event_hash, event.hash_alg)

                self._conn.execute(
                    """INSERT INTO audit_events
                       (event_id, event_type, principal_id, scope, timestamp,
                        correlation_id, outcome, details, event_hash, prev_event_hash,
                        seq, hash_alg, link_hash)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        event.event_id,
                        event.event_type.value,
                        event.principal_id,
                        event.scope.value,
                        event.timestamp,
                        event.correlation_id,
                        event.outcome,
                        json.dumps(event.details, sort_keys=True) if event.details else None,
                        event.event_hash,
                        event.prev_event_hash,
                        seq,
                        event.hash_alg,
                        event.link_hash,
                    ),
                )
                if event.hash_alg == _chain_key.HMAC_ALG:
                    # 记录密钥链起点（只在第一条带密钥事件时落一次）。没有
                    # 这条标记，攻击者把整链降级成 sha256 后再等一条正常带
                    # 密钥追加，就会把降级洗成“旧库迁移”并重新变绿。
                    self._conn.execute(
                        "INSERT OR IGNORE INTO chain_key_state "
                        "(id, enabled_from_seq) VALUES (1, ?)",
                        (seq,),
                    )
                self._conn.execute(
                    """INSERT INTO chain_state (id, last_seq, last_hash,
                        last_link_hash) VALUES (1, ?, ?, ?)
                       ON CONFLICT(id) DO UPDATE SET
                           last_seq = excluded.last_seq,
                           last_hash = excluded.last_hash,
                           last_link_hash = excluded.last_link_hash""",
                    (seq, event.event_hash, event.link_hash),
                )
                # Per-append lease (U39): yield it in the SAME transaction, so
                # the moment this append commits another process may take over.
                # Rolling back the append also rolls back the yield -- the two
                # can never disagree.
                self._lease.release_within(self._writer_token)
                self._conn.commit()
                # Keep the process-global last token: after a successful release
                # the row still shows OUR writer_id, so the next append renews
                # instead of fabricating a false fence. Never reset it (a reset
                # would make a reopen look like a superseded token).
                self._writer_token = None
            except Exception:
                self._conn.rollback()
                self._writer_token = None
                raise
        except Exception:
            # Belt and braces: _write_with_retry() also rolls back before it
            # retries, but the connection must never be left mid-transaction
            # on the way out.
            try:
                self._conn.rollback()
            except Exception:  # noqa: BLE001 - the handle may already be dead
                pass
            self._writer_token = None
            raise

        return event

    def log_event_batch(self, events: List[AuditEvent]) -> "AuditBatchResult":
        """Append N events in ONE atomic transaction (Option C1).

        This exists because measurement showed the append ceiling is
        per-transaction cost, not hashing: single appends run ~2k/sec while a
        batch of 250 runs ~23k/sec (see ADR-audit-single-writer-lease.md §8).

        Semantics -- every one of these is deliberate and tested:

        * **Ordering** -- events are appended in list order; ``seq`` increases by
          exactly one per appended event, and ``prev_event_hash`` chains through
          the batch and onto the previously committed tail. Order within a batch
          is therefore the caller's list order, which is the only defensible
          definition for a scheduler-independent pipeline.
        * **Atomicity** -- all-or-nothing. "Committed" means every non-duplicate
          event in the batch is durable. A crash mid-batch rolls the whole batch
          back: never a partial batch, never a gap in ``seq``.
        * **Idempotency** -- a caller-supplied ``event_id`` that is already
          committed is skipped: it consumes no seq and creates no duplicate.
          This is what makes retry-after-uncertain-outcome safe, and it is the
          reason a batched pipeline does not silently duplicate evidence.
        * **Fencing** -- the lease is taken once per batch, inside the same
          transaction, so a fenced writer is still refused.
        * **Fail-closed** -- if the batch cannot commit the error propagates and
          the mandatory-evidence gate denies the governed action.

        Returns :class:`AuditBatchResult`.
        """
        if not events:
            return AuditBatchResult(appended=[], duplicates=[])
        self._rebind_to_env_if_changed()
        token = _begin_audit_write()
        try:
            result = self._log_event_batch_locked(events)
        except BaseException as exc:
            _end_audit_write(token, False, exc)
            raise
        else:
            _end_audit_write(token, True)
            self._maybe_prune()
            return result

    def _log_event_batch_locked(
        self, events: List[AuditEvent], name: str = "_attempt_log_event_batch",
        kind: str = "log_event_batch",
        callers: Optional[List[Dict[str, Any]]] = None,
    ) -> "AuditBatchResult":
        try:
            return self._write_with_retry(
                lambda: self._attempt_log_event_batch(events),
                name=name,
            )
        except Exception as exc:
            # Same fail-closed contract as the single append (CRIT-1C / D17).
            # ``kind`` names the caller-facing entry point (log_event via
            # group-commit vs the public log_event_batch), so operators
            # reading the durable alert file are not misled by the
            # transport. One durable alert line PER CALLER that failed
            # with this transaction (group-commit: one descriptor per
            # queued log_event; public log_event_batch: the single
            # caller, however many events it carried), each line
            # traceable to that caller's event(s). All lines land in
            # one write+fsync (see _write_audit_failure_alerts), so
            # per-caller lines do not revive the fsync-storm concern
            # that originally argued for a single line. The global
            # failure counter advances per caller, matching write-health.
            # Recorded only here, after retries are exhausted, so a
            # retried attempt never duplicates a caller's line.
            record_audit_failure(
                self._db_path, kind=kind, error=exc, events=len(events),
                callers=callers if callers else [self._alert_caller(events)])
            raise

    def _attempt_log_event_batch(self, events: List[AuditEvent]) -> "AuditBatchResult":
        conn = self._conn
        # 同一批事件必须使用同一种算法；密钥首次生成在事务外完成。
        batch_alg = self._append_hash_alg()
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                self._writer_token = self._lease.acquire_within(
                    owner=self._lease_owner(),
                    writer_id=_process_writer_id(),
                    boot_gen=_process_boot_gen(),
                    my_last_token=_get_last_token(),
                )
                _set_last_token(self._writer_token)
                require_writer_lease(self._lease, self._writer_token)

                state = conn.execute(
                    "SELECT last_seq, last_hash, last_link_hash "
                    "FROM chain_state WHERE id = 1"
                ).fetchone()
                if state:
                    last_seq, prev_hash = state[0], state[1]
                    prev_link = state[2] if len(state) > 2 else None
                else:
                    last_seq, prev_hash, prev_link = 0, None, None

                # Idempotency: which of these event_ids are already committed?
                existing: set = set()
                ids = [e.event_id for e in events if e.event_id]
                # Hot path: chunked_batches pays 4 supervisor IPC
                # judgements per call; a <=500-id batch is one IN
                # query by construction (internal hex ids, fixed
                # size), so only larger batches need the chunking
                # authority. Per-append IPC made 40k conversation
                # appends exceed the 300s CI timeout
                # (ci53068395721 stream-export + employee closure).
                id_chunks = ([ids] if len(ids) <= 500
                             else chunked_batches(ids, 500))
                for chunk in id_chunks:
                    placeholders = ",".join("?" * len(chunk))
                    rows = conn.execute(
                        f"SELECT event_id FROM audit_events "
                        f"WHERE event_id IN ({placeholders})",
                        chunk,
                    ).fetchall()
                    existing.update(row[0] for row in rows)

                appended: List[AuditEvent] = []
                duplicates: List[str] = []
                seen: set = set()
                # 密钥链起点标记整批只写一次。逐事件 INSERT OR IGNORE 会让每
                # 条带密钥事件都多一次 B-tree 查找，10 万条实测多付 ~30% 耗时。
                epoch_marked = conn.execute(
                    "SELECT 1 FROM chain_key_state WHERE id = 1"
                ).fetchone() is not None

                for event in events:
                    if not event.event_id:
                        event.event_id = uuid.uuid4().hex
                    # Same defaulting rule as the single append: a caller that
                    # omits correlation_id gets a fresh one, instead of being
                    # rejected by the NOT NULL column.
                    if not event.correlation_id:
                        event.correlation_id = uuid.uuid4().hex
                    if event.event_id in existing or event.event_id in seen:
                        duplicates.append(event.event_id)
                        continue
                    seen.add(event.event_id)

                    last_seq += 1
                    event.prev_event_hash = prev_hash
                    # 只给“没指定算法”的事件套用本批算法；调用方显式写入的
                    # 算法保持原样（未知算法仍会在 compute_hash 处报错并整批
                    # 回滚——批量追加必须是全有或全无）。
                    if event.hash_alg in (None, DEFAULT_HASH_ALG):
                        event.hash_alg = batch_alg
                    event.event_hash = event.compute_hash()
                    event.link_hash = _verification.link_hash(
                        prev_link, event.event_hash, event.hash_alg)

                    conn.execute(
                        """INSERT INTO audit_events
                           (event_id, event_type, principal_id, scope, timestamp,
                            correlation_id, outcome, details, event_hash,
                            prev_event_hash, seq, hash_alg, link_hash)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            event.event_id,
                            event.event_type.value,
                            event.principal_id,
                            event.scope.value,
                            event.timestamp,
                            event.correlation_id,
                            event.outcome,
                            json.dumps(event.details, sort_keys=True)
                            if event.details else None,
                            event.event_hash,
                            event.prev_event_hash,
                            last_seq,
                            event.hash_alg,
                            event.link_hash,
                        ),
                    )
                    if event.hash_alg == _chain_key.HMAC_ALG and not epoch_marked:
                        # 同单条路径：记录密钥链起点，防止“整链降级后再等
                        # 一条正常追加”把降级洗成旧库迁移。
                        conn.execute(
                            "INSERT OR IGNORE INTO chain_key_state "
                            "(id, enabled_from_seq) VALUES (1, ?)",
                            (last_seq,),
                        )
                        epoch_marked = True
                    prev_hash = event.event_hash
                    prev_link = event.link_hash
                    appended.append(event)

                if appended:
                    conn.execute(
                        """INSERT INTO chain_state (id, last_seq, last_hash,
                            last_link_hash)
                           VALUES (1, ?, ?, ?)
                           ON CONFLICT(id) DO UPDATE SET
                               last_seq = excluded.last_seq,
                               last_hash = excluded.last_hash,
                               last_link_hash = excluded.last_link_hash""",
                        (last_seq, prev_hash, prev_link),
                    )
                self._lease.release_within(self._writer_token)
                conn.commit()
                self._writer_token = None
            except Exception:
                conn.rollback()
                self._writer_token = None
                raise
        except Exception:
            # Same belt-and-braces guarantee as the single-append path.
            try:
                conn.rollback()
            except Exception:  # noqa: BLE001 - the handle may already be dead
                pass
            self._writer_token = None
            raise

        return AuditBatchResult(appended=appended, duplicates=duplicates)

    # ------------------------------------------------------------------ #
    # Retention (bounded storage, still-verifiable retained chain)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _retention_state(conn) -> Tuple[int, Optional[str], Optional[str]]:
        """The retained floor: (pruned_through_seq, hash, link_hash)."""
        try:
            row = conn.execute(
                "SELECT pruned_through_seq, pruned_through_hash, "
                "pruned_through_link_hash FROM retention_state WHERE id = 1"
            ).fetchone()
        except sqlite3.Error:
            # A database created before retention existed: floor is genesis.
            return 0, None, None
        if row is None:
            return 0, None, None
        return int(row[0] or 0), row[1], row[2]

    def _append_retention_anchor(
            self, kind: str, floor_seq: int,
            floor_hash: Optional[str], floor_link: Optional[str],
            tail_seq: int, tail_hash: Optional[str]) -> None:
        """Append the out-of-DB retention-floor witness (retention_anchor.py).

        Called AFTER the prune/checkpoint/segment transaction commits: the
        DB is the authority for the floor, the anchor file is its external
        witness. A crash in between leaves ``anchor_behind`` (visible
        evidence gap), never a false mismatch. Append failure is recorded
        and logged, not raised into the prune/append path -- the prune
        already landed; what must not happen is it landing silently
        unwitnessed. Identical consecutive records are de-duplicated so
        checkpoint cadence cannot grow the file without new information.
        """
        record = {
            "kind": kind,
            "pruned_through_seq": int(floor_seq),
            "pruned_through_hash": floor_hash,
            "pruned_through_link_hash": floor_link,
            "tail_seq": int(tail_seq),
            "tail_hash": tail_hash,
        }
        try:
            # Read-check-append must hold the cross-process lock or two
            # processes can interleave into a regressing (corrupt
            # forever) anchor file; append_anchor_guarded owns that.
            outcome = _retention_anchor.append_anchor_guarded(
                self._db_path, record)
            if outcome == "regressing" and kind != "checkpoint":
                # DB regressed against its witness; assess_anchor will
                # report the mismatch from the existing records. A
                # checkpoint behind the witnessed tail adds nothing
                # and is skipped quietly.
                self._retention_anchor_error = (
                    f"{kind} floor/tail "
                    f"{record['pruned_through_seq']}/"
                    f"{record['tail_seq']} behind external anchor")
            elif outcome == "appended":
                self._retention_anchor_error = None
        except Exception as exc:  # noqa: BLE001 - witness failure is surfaced
            self._retention_anchor_error = f"{type(exc).__name__}: {exc}"
            logger.warning(
                "audit retention external anchor append failed on %s "
                "(floor %s tail %s unwitnessed): %s",
                self._db_path, floor_seq, tail_seq, exc)

    def retention_anchor_status(self) -> Dict[str, Any]:
        """External retention-anchor verdict for the live DB.

        ``ok`` / ``unknown`` (no witness recorded -- honest unknown, never
        verified) / ``anchor_behind`` / ``mismatch`` (rollback or swapped
        DB) / ``corrupt`` (fail-closed). See retention_anchor.assess_anchor.
        """
        if self._conn is None:
            return {
                "status": "unknown",
                "reason": "store unavailable; anchor not assessed",
                "anchor_file": _retention_anchor.anchor_path_for(
                    self._db_path),
                "anchor": None,
            }

        def _read(conn):
            floor, floor_hash, _link = self._retention_state(conn)
            row = conn.execute(
                "SELECT last_seq, last_hash FROM chain_state WHERE id = 1"
            ).fetchone()
            tail_seq = int(row[0]) if row else 0
            tail_hash = row[1] if row else None

            def hash_at_seq(seq: int) -> Optional[str]:
                found = conn.execute(
                    "SELECT event_hash FROM audit_events WHERE seq = ?",
                    (seq,)).fetchone()
                return found[0] if found else None

            return _retention_anchor.assess_anchor(
                self._db_path, floor_seq=floor, floor_hash=floor_hash,
                tail_seq=tail_seq, tail_hash=tail_hash,
                hash_at_seq=hash_at_seq)

        status = self._read_only(_read)
        if self._retention_anchor_error:
            status["last_append_error"] = self._retention_anchor_error
        return status

    def _audit_disk_bytes(self) -> int:
        """Bytes currently held by the audit DB family (db + wal + shm)."""
        total = 0
        for suffix in ("", "-wal", "-shm"):
            try:
                total += os.path.getsize(self._db_path + suffix)
            except OSError:
                pass
        return total

    def _retention_plan(self, conn) -> Tuple[int, int, int]:
        """Compute one bounded prune pass: (cut_seq, floor_seq, tail_seq).

        Read-only. ``cut_seq == floor_seq`` means nothing is due this pass.
        The pass is bounded in TWO independent ways so an append is never
        stalled by a multi-second DELETE:
          * the newest ``min_keep`` events are untouchable;
          * at most ``max_delete`` rows are removed per pass.
        """
        cfg = self._retention
        floor, _hash, _link = self._retention_state(conn)
        tail = _verification.tail_seq(conn)
        if tail <= floor:
            return floor, floor, tail
        cut = floor
        retained = int(conn.execute(
            "SELECT COUNT(*) FROM audit_events").fetchone()[0])

        def seq_at_position(position: int) -> Optional[int]:
            """Seq of the ``position``-th oldest retained event (1-based).

            Position-based, not floor+count arithmetic: a segmented
            chain's seqs start far past the floor (timestamp-epoch
            anchor) and a gapped chain's seqs are sparse, so
            ``floor + n`` names a seq that does not exist and the
            prune silently stalled forever (residual-C probe).
            """
            if position <= 0 or position > retained:
                return None
            # Scan from the nearer end so a huge backlog does not turn
            # planning into a full index walk.
            if position <= retained // 2:
                row = conn.execute(
                    "SELECT seq FROM audit_events "
                    "ORDER BY seq ASC, rowid ASC LIMIT 1 OFFSET ?",
                    (position - 1,)).fetchone()
            else:
                row = conn.execute(
                    "SELECT seq FROM audit_events "
                    "ORDER BY seq DESC, rowid DESC LIMIT 1 OFFSET ?",
                    (retained - position,)).fetchone()
            return int(row[0]) if row else None

        if cfg["max_rows"] and retained > cfg["max_rows"]:
            candidate = seq_at_position(retained - cfg["max_rows"])
            if candidate is not None:
                cut = max(cut, candidate)
        if cfg["days"]:
            # 用防跳变时钟：系统时间被前跳（手动改时间/VM 恢复）时不能把
            # 仍在保留期内的审计证据一次性当"过期"删掉。
            age_cutoff = stable_now_epoch() - cfg["days"] * 86400
            # P2: force the timestamp index. The planner otherwise walks
            # uidx_seq backwards (to maximise seq first) and probes the
            # table for EVERY row's timestamp -- on a ~105MB DB with zero
            # expired rows that is a full-table random-read scan: measured
            # 183s cold-cache, which is the soak §28 15-47s stall itself.
            # INDEXED BY idx_timestamp scans only rows with timestamp <
            # cutoff (0.01s for the same DB, identical result: the hint
            # changes the plan, never the rows). idx_timestamp is created
            # by _init_db (_SCHEMA_STATEMENTS), so it always exists here.
            row = conn.execute(
                "SELECT MAX(seq) FROM audit_events "
                "INDEXED BY idx_timestamp WHERE timestamp < ?",
                (age_cutoff,)).fetchone()
            if row and row[0]:
                cut = max(cut, int(row[0]))
        if cfg["max_bytes"]:
            # Free pages are ALREADY reclaimed space, so only live bytes count
            # toward the ceiling -- otherwise every pass would keep deleting
            # while the file itself no longer grows.
            page = int(conn.execute("PRAGMA page_size").fetchone()[0] or 4096)
            free_pages = int(
                conn.execute("PRAGMA freelist_count").fetchone()[0] or 0)
            live = max(0, self._audit_disk_bytes() - free_pages * page)
            if live > cfg["max_bytes"]:
                avg = max(1, live // max(1, retained))
                over = (live - cfg["max_bytes"] + avg - 1) // avg
                candidate = seq_at_position(min(over, retained))
                if candidate is not None:
                    cut = max(cut, candidate)
        # The newest min_keep events are untouchable -- by count, not
        # by seq distance (sparse seqs near the tail would otherwise
        # let an age cut delete into the kept window).
        if retained <= cfg["min_keep"]:
            return floor, floor, tail
        keep_start = seq_at_position(retained - cfg["min_keep"] + 1)
        if keep_start is not None:
            cut = min(cut, keep_start - 1)
        delete_cap = seq_at_position(min(cfg["max_delete"], retained))
        if delete_cap is not None:
            cut = min(cut, delete_cap)
        if cut > floor:
            # The cut must name a real event: _prune_once anchors the
            # floor on that row, and a gap seq would stall the pass.
            row = conn.execute(
                "SELECT MAX(seq) FROM audit_events "
                "WHERE seq <= ? AND seq > ?", (cut, floor)).fetchone()
            cut = int(row[0]) if row and row[0] is not None else floor
        return cut, floor, tail

    def _maybe_prune(self) -> None:
        """Throttled retention + storage maintenance (never fails writes).

        Only the throttle check runs on the caller's thread: the heartbeat
        (``local_heartbeat``) and gateway request handlers call
        :meth:`log_event` synchronously on the event-loop thread, so running
        the retention scan here stalled the loop for 15-47s on a ~90MB audit
        DB (soak §28). The scan + prune + storage maintenance now run on a
        dedicated single-worker background thread
        (:meth:`_schedule_prune_background`); this method returns as soon as
        the pass is scheduled. Retention semantics are unchanged -- the same
        policy, the same bounds, the same rows deleted -- only the thread
        that does the work moved.
        """
        cfg = self._retention
        now = time.time()
        if now - self._retention_last_check < cfg["interval"]:
            return
        self._retention_last_check = now
        self._schedule_prune_background()

    def _schedule_prune_background(self) -> None:
        """Queue one retention pass on the background pruner (non-blocking).

        At most one pass is queued/running at a time: heartbeats fire far
        more often than a pass takes, and a backlog of stale passes would
        only re-scan the same DB. A pass that is already pending covers the
        newly due check -- it re-reads the live policy and floor when it
        runs, so nothing due is skipped.
        """
        with self._prune_guard:
            if self._prune_scheduled or self._rebinding:
                # During an env rebind a new pass could plan on one
                # database and delete through a connection to the other.
                # Skipping retains evidence; the next interval reschedules.
                return
            self._prune_scheduled = True
            executor = self._prune_executor
            if executor is None:
                executor = concurrent.futures.ThreadPoolExecutor(
                    max_workers=1, thread_name_prefix="audit-retention")
                self._prune_executor = executor
            # Submit + publish the future under the guard: a waiter in
            # the old submit window saw scheduled=True with the previous
            # (or no) future and reported the outstanding pass done.
            # submit() only queues; the worker's flag-clear waits on the
            # guard until the future is published, so no deadlock.
            try:
                self._prune_future = executor.submit(
                    self._run_prune_background)
            except RuntimeError:
                # Executor shut down (interpreter teardown): never fail
                # the append path; the next throttled check re-schedules.
                self._prune_scheduled = False
                logger.warning(
                    "audit retention pass dropped (pruner shut down) on %s; "
                    "evidence retained", self._db_path)
                return

    def _open_worker_connection(self):
        """A short-lived write connection owned by one background pass.

        Mirrors the write-connection setup of :meth:`_init_db` (busy timeout,
        incremental auto_vacuum, no-mmap DELETE journal mode, durability
        level) but performs no DDL and takes no lease: the schema already
        exists and the pass only touches existing tables. The worker must
        never use the shared ``self._conn`` -- another thread may close it
        at any time (tests do ``store._conn.close()`` directly), and using
        a closed connection from a second thread segfaults inside the
        sqlite3 C layer. A failure to open skips the pass (evidence
        retained; the next throttled check retries).
        """
        conn = connect_sqlite(str(self._db_path), timeout=_SQLITE_BUSY_TIMEOUT_SEC, check_same_thread=False)
        try:
            # Set auto_vacuum ONLY when it is not already INCREMENTAL:
            # executing the pragma unconditionally rewrites page 1 (and
            # bumps the change counter) even when the value is unchanged,
            # which visibly mutates the file -- a read-only monitor hashing
            # the store (no-fork gate) would report a modification.
            try:
                if self._read_auto_vacuum(conn) != _AUTO_VACUUM_INCREMENTAL:
                    conn.execute("PRAGMA auto_vacuum=INCREMENTAL")
            except sqlite3.Error:
                pass
            apply_no_mmap(conn)
            configure_audit_durability(conn, _synchronous_level())
        except Exception:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass
            raise
        return conn

    def _run_prune_background(self) -> None:
        """Background-thread entry: run one retention pass, then clear flag."""
        try:
            try:
                conn = self._open_worker_connection()
            except Exception:  # noqa: BLE001 - pass skipped, evidence kept
                logger.warning(
                    "audit retention pass skipped (worker connection failed)"
                    " on %s; evidence retained", self._db_path, exc_info=True)
                return
            try:
                self._prune_now(conn)
            finally:
                try:
                    conn.close()
                except Exception:  # noqa: BLE001
                    pass
        finally:
            with self._prune_guard:
                self._prune_scheduled = False

    def wait_for_background_prune(self, timeout: float = 30.0) -> bool:
        """Block until the queued/running retention pass finishes.

        Test/diagnostics helper only -- the production append path never
        waits. Returns True when no pass is outstanding or the outstanding
        pass completed within ``timeout``; False on timeout or if the pass
        raised (the pass itself already logs and retains evidence).
        """
        with self._prune_guard:
            future = self._prune_future
            scheduled = self._prune_scheduled
        if future is None:
            # Scheduled with no published future is outstanding, never
            # "done" (tampered/legacy state must not false-green).
            return not scheduled
        if scheduled and future.done():
            # A completed future cannot represent a still-scheduled pass
            # (the worker clears the flag before its future completes).
            return False
        # Garbage/None/inf timeouts read the bounded default instead of
        # hanging the waiter forever (timeout_value single authority).
        from src.common.timeout_value import timeout_seconds_or_default

        judged = timeout_seconds_or_default(timeout, 30.0, high=3600.0)
        try:
            future.result(timeout=judged)
        except concurrent.futures.TimeoutError:
            return False
        except Exception:  # noqa: BLE001 - worker failure is already logged
            return False
        return True

    def _prune_now(self, conn=None) -> None:
        """Run one retention pass + storage maintenance (background thread).

        The body is the former synchronous ``_maybe_prune`` verbatim: the
        throttle decision is made by the caller before scheduling. ``conn``
        is the worker-owned connection from :meth:`_open_worker_connection`
        (``None`` = shared connection, for direct/synchronous callers).
        Never raises into the append path -- failures are logged and the
        evidence is retained.
        """
        cfg = self._retention
        if cfg["enabled"]:
            try:
                cut, floor, _tail = self._read_only(self._retention_plan)
            except Exception:  # noqa: BLE001 - retention must not break appends
                logger.warning(
                    "audit retention planning failed on %s; evidence retained",
                    self._db_path, exc_info=True)
                cut = floor = 0
            if cut > floor:
                try:
                    self._prune_once(conn)
                except Exception:  # noqa: BLE001 - already-logged evidence stays
                    logger.warning(
                        "audit retention prune failed on %s; evidence retained",
                        self._db_path, exc_info=True)
        # Storage maintenance runs even when retention is disabled: an
        # append-only store still leaves a growing ``-wal`` and a legacy DB still
        # needs its one-time auto_vacuum migration.
        self._maybe_maintain_storage(conn)
        # Periodic verified backup of the restore source, on this same
        # background maintenance tick (no new thread/scheduler). Due-check
        # and backoff live in _maybe_backup; failures never raise here.
        self._maybe_backup()

    # -- periodic backup producer -------------------------------------------
    # Interface for ready/observability (shard B reads this): get_stats()
    # carries a "backup" dict, also returned verbatim by backup_status():
    #   enabled: bool            producer on (env + backup_path configured)
    #   backup_path: str         restore-source path recovery reads
    #   ok: bool                 last attempt succeeded AND a verified
    #                            backup is installed (False before the
    #                            first success / after a failed attempt)
    #   last_backup_at: float|None   epoch of last verified install
    #   last_backup_seq: int|None    chain tail seq of that backup
    #   last_backup_hash: str|None   chain tail hash of that backup
    #   last_attempt_at: float|None  epoch of last attempt (any outcome)
    #   last_error: str|None         why the last attempt did not install
    #   consecutive_failures: int
    #   next_attempt_at: float|None  backoff / interval gate for next run
    #   interval_sec / keep / max_age_days: effective policy
    #   generations: int         files currently retained (incl. current)
    # The same dict (minus generations) is persisted atomically to
    # "<backup_path>.json" so status survives restart; the backup file
    # itself remains the only restore source -- the sidecar is observability,
    # never trusted for recovery decisions (recovery re-probes the file).

    def _backup_sidecar_path(self) -> Optional[str]:
        return f"{self._backup_path}.json" if self._backup_path else None

    def _backup_fingerprint_now(self):
        """(inode, size, mtime_ns) of the restore source, or None
        when missing / not a regular file. Cheap stat used by
        backup_status() to notice live deletion/swap without an
        integrity_check on every ready probe."""
        if not self._backup_path:
            return None
        try:
            st = os.stat(self._backup_path)
        except OSError:
            return None
        import stat as _stat
        if not _stat.S_ISREG(st.st_mode):
            return None
        return (st.st_ino, st.st_size, st.st_mtime_ns)

    def _load_backup_status(self) -> Dict[str, Any]:
        cfg = self._backup_cfg
        status: Dict[str, Any] = {
            "enabled": bool(cfg["enabled"] and self._backup_path),
            "backup_path": self._backup_path,
            "ok": False,
            "last_backup_at": None,
            "last_backup_seq": None,
            "last_backup_hash": None,
            "last_attempt_at": None,
            "last_error": None,
            "consecutive_failures": 0,
            "next_attempt_at": None,
            "interval_sec": cfg["interval"],
            "keep": cfg["keep"],
            "max_age_days": cfg["max_age_days"],
        }
        self._backup_fingerprint = None
        if not self._backup_path:
            return status
        sidecar = self._backup_sidecar_path()
        try:
            saved = load_json_file(sidecar)
            if isinstance(saved, dict):
                for key in ("ok", "last_backup_at", "last_backup_seq",
                            "last_backup_hash", "last_attempt_at",
                            "last_error", "consecutive_failures",
                            "next_attempt_at"):
                    if key in saved:
                        status[key] = saved[key]
        except (OSError, ValueError):
            pass  # missing/corrupt sidecar: seed from the backup file below
        # Validate sidecar field types/ranges: the sidecar is
        # observability, never proof. A tampered ok=true/fresh
        # timestamp with a missing or corrupt backup file read as
        # ready-ok before this check (2026-12-24 probe).
        now = time.time()

        def _ts(value):
            return (float(value) if isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and 0 < float(value) <= now + 300 else None)

        status["ok"] = status["ok"] is True
        status["last_backup_at"] = _ts(status["last_backup_at"])
        status["last_attempt_at"] = _ts(status["last_attempt_at"])
        nxt = status["next_attempt_at"]
        status["next_attempt_at"] = (
            float(nxt) if isinstance(nxt, (int, float))
            and not isinstance(nxt, bool)
            and 0 < float(nxt) <= now + 3900 else None)
        seq = status["last_backup_seq"]
        status["last_backup_seq"] = (
            seq if isinstance(seq, int) and not isinstance(seq, bool)
            and seq >= 0 else None)
        if not isinstance(status["last_backup_hash"], str):
            status["last_backup_hash"] = None
        if not isinstance(status["last_error"], str):
            status["last_error"] = None
        fails = status["consecutive_failures"]
        status["consecutive_failures"] = (
            fails if isinstance(fails, int)
            and not isinstance(fails, bool) and fails >= 0 else 0)
        if status["ok"]:
            # An ok claim must be proven against the file itself:
            # verified snapshot whose tail matches the claim.
            probe = _verify_backup_snapshot(self._backup_path)
            proven = (
                probe["verified"]
                and status["last_backup_at"] is not None
                and status["last_backup_seq"] is not None
                and probe.get("tail_seq") == status["last_backup_seq"]
                and (status["last_backup_hash"] is None
                     or probe.get("tail_hash")
                     == status["last_backup_hash"])
                and self._backup_continuity_ok(
                    probe, status["last_backup_seq"],
                    status["last_backup_hash"]))
            if proven:
                self._backup_fingerprint = self._backup_fingerprint_now()
            else:
                status["ok"] = False
                status["last_error"] = (
                    "backup sidecar claimed ok but the backup file is "
                    "missing or unverified; not reporting ok")
                status["consecutive_failures"] = max(
                    1, status["consecutive_failures"])
                status["last_backup_at"] = None
                status["next_attempt_at"] = None
        if status["last_backup_at"] is None and os.path.exists(
                self._backup_path) and not status["last_error"]:
            # A backup installed by an earlier build/process with no sidecar
            # (or a lost sidecar): report its real mtime/tail, verified by
            # the same probe recovery uses -- never invent freshness.
            probe = _verify_backup_snapshot(self._backup_path)
            if probe["verified"] and self._backup_continuity_ok(probe):
                mtime = None
                with contextlib.suppress(OSError):
                    mtime = os.path.getmtime(self._backup_path)
                if mtime is not None and mtime <= now + 300:
                    status["last_backup_at"] = mtime
                    status["last_backup_seq"] = probe.get("tail_seq")
                    status["last_backup_hash"] = probe.get("tail_hash")
                    status["ok"] = True
                    self._backup_fingerprint = \
                        self._backup_fingerprint_now()
        return status

    def _backup_continuity_ok(self, probe, claimed_seq=None,
                              claimed_hash=None) -> bool:
        """False only on a proven fork between backup and known chain.

        A verified snapshot of a DIFFERENT chain (higher tail, valid
        hashes) was adopted as ok by seq comparison alone (residual-C
        probe). Continuity anchors, when available: the previously
        claimed backup tail event, and the live chain's event at the
        overlapping seq. Unprovable anchors (pruned/corrupt live file)
        do not block -- they also do not prove anything.
        """
        if not self._backup_path:
            return True
        if _snapshot_contains(
                self._backup_path, claimed_seq, claimed_hash) is False:
            return False
        backup_tail = probe.get("tail_seq")
        if not isinstance(backup_tail, int) or backup_tail <= 0:
            return True
        conn = None
        # 结辩：except 分支的 True 只表示「未证明分叉」（docstring 明示
        # unprovable anchors do not block），已证明的分叉在上方显式
        # return False；探针读不出不冒充连续性已验证，调用方另有
        # backup_status 暴露探针状态。不是谎报成功。
        try:  # nosemgrep: jarvis-swallow-exception-return-success
            conn = connect_sqlite_readonly(self._db_path, timeout=5.0)
            state = conn.execute(
                "SELECT last_seq, last_hash FROM chain_state "
                "WHERE id = 1").fetchone()
            if not state or not isinstance(state[0], int) or state[0] <= 0:
                return True
            overlap = min(backup_tail, state[0])
            if overlap == state[0]:
                live_hash = state[1]
            else:
                floor = 0
                floor_hash = None
                try:
                    frow = conn.execute(
                        "SELECT pruned_through_seq, pruned_through_hash "
                        "FROM retention_state WHERE id = 1").fetchone()
                    if frow and isinstance(frow[0], int):
                        floor, floor_hash = frow[0], frow[1]
                except sqlite3.Error:
                    pass
                if overlap == floor:
                    live_hash = floor_hash
                elif overlap > floor:
                    row = conn.execute(
                        "SELECT event_hash FROM audit_events "
                        "WHERE seq = ? LIMIT 2", (overlap,)).fetchall()
                    live_hash = row[0][0] if len(row) == 1 else None
                else:
                    live_hash = None
            return _snapshot_contains(
                self._backup_path, overlap, live_hash) is not False
        except Exception:  # noqa: BLE001 - unproven, not a fork verdict
            return True
        finally:
            if conn is not None:
                with contextlib.suppress(Exception):
                    conn.close()

    def backup_status(self) -> Dict[str, Any]:
        """Current periodic-backup status (see interface note above).

        Reconciled against the file on every call (stat only): a
        backup deleted or swapped after startup must not keep
        reading ok until the stale window, and a peer-installed
        newer verified backup is adopted. A changed fingerprint
        triggers one snapshot verification, not one per probe.
        """
        if self._backup_path:
            fingerprint = self._backup_fingerprint_now()
            with self._backup_guard:
                status = dict(self._backup_status)
                known = getattr(self, "_backup_fingerprint", None)
            if fingerprint is None:
                if status.get("ok"):
                    with self._backup_guard:
                        self._backup_status.update({
                            "ok": False,
                            "last_backup_at": None,
                            "last_error": (
                                "backup file missing or not a regular "
                                "file; not reporting ok"),
                            "next_attempt_at": None,
                        })
                        status = dict(self._backup_status)
                self._backup_fingerprint = None
            elif fingerprint != known:
                probe = _verify_backup_snapshot(self._backup_path)
                # Accept only if the file did not change under us.
                if self._backup_fingerprint_now() == fingerprint:
                    claimed = status.get("last_backup_seq")
                    tail = probe.get("tail_seq")
                    continuity_ok = probe["verified"] and \
                        self._backup_continuity_ok(
                            probe, claimed,
                            status.get("last_backup_hash"))
                    if continuity_ok and (
                            claimed is None
                            or (tail is not None and tail >= claimed)):
                        mtime = None
                        with contextlib.suppress(OSError):
                            mtime = os.path.getmtime(self._backup_path)
                        with self._backup_guard:
                            # Preserve a recorded failure: a verified
                            # file from before the failed attempt is
                            # not a new success. Adopt only when the
                            # tail advanced or no failure is recorded.
                            if not status.get("last_error") or (
                                    claimed is not None and tail is not None
                                    and tail > claimed):
                                self._backup_status.update({
                                    "ok": True,
                                    "last_backup_at": (
                                        mtime if mtime is not None
                                        and mtime <= time.time() + 300
                                        else status.get("last_backup_at")),
                                    "last_backup_seq": tail,
                                    "last_backup_hash": probe.get(
                                        "tail_hash"),
                                    "last_error": None,
                                    "consecutive_failures": 0,
                                })
                            status = dict(self._backup_status)
                    elif status.get("ok") or (
                            probe["verified"] and not continuity_ok):
                        with self._backup_guard:
                            self._backup_status.update({
                                "ok": False,
                                "last_backup_at": None,
                                "last_error": (
                                    "backup file is a verified snapshot "
                                    "of a different chain (continuity "
                                    "check failed); not reporting ok"
                                    if probe["verified"]
                                    and not continuity_ok else
                                    "backup file changed and no longer "
                                    "verifies; not reporting ok"),
                                "next_attempt_at": None,
                            })
                            status = dict(self._backup_status)
                    self._backup_fingerprint = fingerprint
            else:
                with self._backup_guard:
                    status = dict(self._backup_status)
        else:
            with self._backup_guard:
                status = dict(self._backup_status)
        status["generations"] = len(self._backup_generation_paths())
        return status

    def _backup_generation_indexed(self) -> List[Tuple[int, str]]:
        """(index, path) for rotated generations, ascending.

        Scans the directory instead of stopping at the first missing
        index: a gap (.1 deleted, .2 present) previously hid every
        older generation from the count, age prune, and rotation --
        unbounded retention behind a correct-looking count.
        """
        if not self._backup_path:
            return []
        directory = os.path.dirname(os.path.abspath(self._backup_path))
        prefix = os.path.basename(self._backup_path) + "."
        found = []
        try:
            names = os.listdir(directory)
        except OSError:
            return []
        for name in names:
            if not name.startswith(prefix):
                continue
            suffix = name[len(prefix):]
            if suffix.isdigit() and int(suffix) >= 1:
                found.append((int(suffix), os.path.join(directory, name)))
        return sorted(found)

    def _backup_generation_paths(self) -> List[str]:
        """Retained backup files, newest first: current, .1, .2, ..."""
        if not self._backup_path:
            return []
        paths = []
        if os.path.exists(self._backup_path):
            paths.append(self._backup_path)
        paths.extend(path for _idx, path
                     in self._backup_generation_indexed())
        return paths

    def _persist_backup_status(self) -> None:
        sidecar = self._backup_sidecar_path()
        if not sidecar:
            return
        with self._backup_guard:
            payload = dict(self._backup_status)
        try:
            atomic_write_json(sidecar, payload)
        except Exception:  # noqa: BLE001 - observability must not fail backup
            logger.warning(
                "audit backup status sidecar write failed on %s",
                sidecar, exc_info=True)

    def _maybe_backup(self) -> None:
        """Due-check wrapper for the maintenance tick; never raises."""
        try:
            if not self._backup_cfg["enabled"] or not self._backup_path:
                return
            now = time.time()
            with self._backup_guard:
                status = dict(self._backup_status)
            next_at = status.get("next_attempt_at")
            if next_at is not None and now < float(next_at):
                return
            last = status.get("last_backup_at")
            if last is not None and now - float(last) < \
                    self._backup_cfg["interval"]:
                return
            self.run_backup_now()
        except Exception:  # noqa: BLE001 - maintenance must not break appends
            logger.warning(
                "audit periodic backup tick failed on %s; previous verified "
                "backup retained", self._db_path, exc_info=True)

    def run_backup_now(self, *, force: bool = False) -> Dict[str, Any]:
        """Generate + verify + install one audit backup; return its status.

        ``force`` bypasses the interval/backoff gates (operator/test entry);
        the periodic tick calls without it. Never raises for storage faults
        and never quarantines: a failed attempt (quota IOERR/FULL, busy,
        corrupt source, stale snapshot) leaves the previous verified backup
        installed, records ok=False + last_error, and backs off. Success
        means the snapshot passed integrity + tail reconciliation, did not
        rewind seq behind the current verified backup, and was atomically
        installed at ``backup_path`` -- the exact file corruption recovery
        probes before restoring.
        """
        if not self._backup_path:
            return self.backup_status()
        if not force:
            now = time.time()
            with self._backup_guard:
                next_at = self._backup_status.get("next_attempt_at")
            if next_at is not None and now < float(next_at):
                return self.backup_status()
        # One producer across processes: a peer already backing up is not an
        # error and must not queue a second full copy behind it.
        try:
            lock_ctx = exclusive_file_lock(
                f"{self._backup_path}.lock", timeout=0,
                description="audit backup")
            lock_ctx.__enter__()
        except TimeoutError:
            return self.backup_status()
        except Exception as exc:  # noqa: BLE001 - record, back off, no raise
            return self._record_backup_failure(f"backup lock failed: {exc}")
        try:
            return self._run_backup_locked()
        finally:
            with contextlib.suppress(Exception):
                lock_ctx.__exit__(None, None, None)

    def _record_backup_failure(self, error: str) -> Dict[str, Any]:
        now = time.time()
        with self._backup_guard:
            failures = int(
                self._backup_status.get("consecutive_failures") or 0) + 1
            backoff = min(
                _BACKUP_BACKOFF_BASE_SEC * (2 ** (failures - 1)),
                _BACKUP_BACKOFF_MAX_SEC)
            self._backup_status.update({
                "ok": False,
                "last_attempt_at": now,
                "last_error": error,
                "consecutive_failures": failures,
                "next_attempt_at": now + backoff,
            })
        logger.warning(
            "audit backup attempt failed on %s (failure %d, retry in %.0fs): "
            "%s; previous verified backup retained, evidence NOT quarantined",
            self._db_path, failures, backoff, error)
        self._persist_backup_status()
        return self.backup_status()

    def _run_backup_locked(self) -> Dict[str, Any]:
        tmp_path = (
            f"{self._backup_path}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}")
        try:
            # Transaction-consistent online snapshot (VACUUM INTO, the one
            # snapshot primitive) -- never a bare copy of the live DB.
            vacuum_into(self._db_path, tmp_path)
            # fsync the snapshot before it can become the restore source.
            fd = os.open(tmp_path, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            probe = _verify_backup_snapshot(tmp_path)
            if not probe["verified"]:
                return self._record_backup_failure(
                    f"snapshot verification failed: {probe['verify_error']}")
            new_tail = probe.get("tail_seq")
            existing = (
                _verify_backup_snapshot(self._backup_path)
                if os.path.exists(self._backup_path) else None)
            if existing is not None and existing["verified"]:
                old_tail = existing.get("tail_seq")
                if new_tail is not None and old_tail is not None \
                        and new_tail < old_tail:
                    # Never rewind the restore source: restoring a rewound
                    # backup would reuse seq and fork the chain.
                    return self._record_backup_failure(
                        f"snapshot tail seq {new_tail} behind current "
                        f"verified backup tail {old_tail}; refusing to "
                        f"rewind restore source")
                self._rotate_backup_generations()
            # Atomic install: recovery either sees the old verified backup
            # or the new verified one, never a partial file.
            os.replace(tmp_path, self._backup_path)
            tmp_path = None
            _fsync_dir(os.path.dirname(os.path.abspath(self._backup_path)))
            self._prune_backup_generations()
            now = time.time()
            with self._backup_guard:
                self._backup_status.update({
                    "ok": True,
                    "last_backup_at": now,
                    "last_backup_seq": new_tail,
                    "last_backup_hash": probe.get("tail_hash"),
                    "last_attempt_at": now,
                    "last_error": None,
                    "consecutive_failures": 0,
                    "next_attempt_at": now + self._backup_cfg["interval"],
                })
            self._backup_fingerprint = self._backup_fingerprint_now()
            self._persist_backup_status()
            return self.backup_status()
        except Exception as exc:  # noqa: BLE001 - transient or not, no raise
            # Quota IOERR/FULL, busy, corrupt source, read-only dir: all are
            # "this attempt did not install", never quarantine, never fake
            # success. Corruption disposition belongs to the write/health
            # path, which re-verifies before moving any evidence.
            code = _primary_sqlite_code(exc)
            label = _SQLITE_CODE_NAMES.get(code, type(exc).__name__)
            return self._record_backup_failure(f"{label}: {exc}")
        finally:
            if tmp_path is not None:
                with contextlib.suppress(OSError):
                    os.unlink(tmp_path)

    def _rotate_backup_generations(self) -> None:
        """Shift current -> .1 -> .2 ... bounded by keep (hardlink first).

        Hardlinking the current backup to .1 before the atomic replace means
        the restore source path is never absent and no second full copy is
        written; filesystems without hardlinks fall back to a copy via a
        temp sibling. Generations at/over the keep bound are dropped here;
        age pruning runs after install in _prune_backup_generations.
        """
        keep = self._backup_cfg["keep"]
        if keep <= 1:
            return
        # Drop generations that would fall beyond the bound after
        # rotation, including any hidden behind a numbering gap.
        for idx, path in self._backup_generation_indexed():
            if idx >= keep - 1:
                with contextlib.suppress(OSError):
                    os.unlink(path)
        for idx in range(keep - 2, 0, -1):
            src = f"{self._backup_path}.{idx}"
            if os.path.exists(src):
                os.replace(src, f"{self._backup_path}.{idx + 1}")
        first = f"{self._backup_path}.1"
        with contextlib.suppress(OSError):
            os.unlink(first)
        try:
            os.link(self._backup_path, first)
        except OSError:
            import shutil  # local: fallback only, hot path stays import-light
            staging = f"{first}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}"
            try:
                shutil.copyfile(self._backup_path, staging)
                os.replace(staging, first)
            finally:
                with contextlib.suppress(OSError):
                    os.unlink(staging)

    def _prune_backup_generations(self) -> None:
        """Bound retained generations by count and age; never the newest.

        The current backup (the restore source) is exempt from both bounds:
        pruning must never delete the latest verified backup, however old.
        """
        keep = self._backup_cfg["keep"]
        max_age_days = self._backup_cfg["max_age_days"]
        cutoff = (
            time.time() - max_age_days * 86400 if max_age_days > 0 else None)
        for idx, path in self._backup_generation_indexed():
            too_many = idx >= keep
            too_old = False
            if cutoff is not None:
                with contextlib.suppress(OSError):
                    too_old = os.path.getmtime(path) < cutoff
            if too_many or too_old:
                with contextlib.suppress(OSError):
                    os.unlink(path)

    # -- storage reclamation helpers ----------------------------------------
    def _wal_bytes(self) -> int:
        """Current size of the ``-wal`` sidecar (0 when it does not exist)."""
        try:
            return os.path.getsize(self._db_path + "-wal")
        except OSError:
            return 0

    def _wal_truncate(self, conn=None) -> None:
        """Best-effort ``wal_checkpoint(TRUNCATE)`` that never blocks writers.

        Charter decision 2 (base): the store no longer runs WAL, so this is
        a no-op -- kept so the periodic maintenance call sites do not need
        to know the journal mode. (A legacy WAL database opened before the
        migration is moved to DELETE by ``apply_no_mmap`` at open time, so
        no live store can reach the checkpoint below.)

        ``busy_timeout`` is temporarily zeroed so a concurrently held read
        snapshot makes the checkpoint return "busy" immediately instead of
        stalling the append path for the full 30s timeout. The previous value
        is restored in ``finally``.

        ``conn`` defaults to the shared write connection; the background
        pruner passes its own short-lived connection so a caller closing
        ``self._conn`` cannot pull the connection out from under the worker
        (use-after-close segfaults in the sqlite3 C layer).
        """
        conn = conn if conn is not None else self._conn
        try:
            mode = str(
                conn.execute("PRAGMA journal_mode").fetchone()[0]
            ).lower()
        except (sqlite3.Error, TypeError, IndexError):
            mode = ""
        if mode != "wal":
            return
        try:
            previous = int(
                conn.execute("PRAGMA busy_timeout").fetchone()[0])
        except (sqlite3.Error, TypeError, IndexError):
            previous = None
        try:
            conn.execute("PRAGMA busy_timeout=0")
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except sqlite3.Error:
            pass
        finally:
            if previous is not None:
                try:
                    conn.execute(f"PRAGMA busy_timeout={previous}")
                except sqlite3.Error:
                    pass

    def _migrate_auto_vacuum(self, conn=None) -> bool:
        """One-time legacy migration: ``auto_vacuum`` NONE -> INCREMENTAL.

        SQLite cannot change auto_vacuum online on a non-empty database; it
        requires setting the pragma and then a full ``VACUUM``. Timing: the
        first maintenance tick after open (not the open path, not a request),
        outside any transaction. Failure handling: this never raises into the
        append path; it backs off ``retry_sec`` (e.g. disk full, DB busy) and
        logs one warning instead of retrying every write.
        """
        if not self._auto_vacuum_pending:
            return True
        cfg = self._storage
        if not cfg["migrate"]:
            return False
        now = time.time()
        if now < self._auto_vacuum_next_attempt:
            return False
        # A VACUUM needs roughly the DB size in temporary space; do not
        # surprise an operator with a multi-GB rewrite on an oversized store.
        size = self._audit_disk_bytes()
        if size > cfg["max_migrate_bytes"]:
            self._auto_vacuum_next_attempt = now + cfg["retry_sec"]
            if not self._auto_vacuum_warned:
                logger.warning(
                    "audit db %s is %d MB with auto_vacuum=NONE; automatic "
                    "reclamation stays off until an operator runs VACUUM "
                    "manually or raises JARVIS_AUDIT_AUTO_VACUUM_MAX_MIGRATE_BYTES",
                    self._db_path, size // (1024 * 1024))
                self._auto_vacuum_warned = True
            return False
        with self._lock:
            conn = conn if conn is not None else self._conn
            if conn.in_transaction:
                # Cannot VACUUM inside an open transaction; retry next tick.
                return False
            try:
                # Truncate the WAL first so VACUUM does not copy a large one.
                self._wal_truncate(conn)
                conn.execute("PRAGMA auto_vacuum=INCREMENTAL")
                conn.execute("VACUUM")
            except Exception:  # noqa: BLE001 - storage maintenance is best-effort
                self._auto_vacuum_next_attempt = now + cfg["retry_sec"]
                if not self._auto_vacuum_warned:
                    logger.warning(
                        "audit db %s auto_vacuum migration (VACUUM) failed; "
                        "freed pages will not be returned until it succeeds "
                        "(retrying in %ds)", self._db_path, int(cfg["retry_sec"]),
                        exc_info=True)
                    self._auto_vacuum_warned = True
                return False
            finally:
                # VACUUM writes new pages through the WAL; truncate again so the
                # migration itself leaves no residual -wal behind.
                self._wal_truncate(conn)
        if self._read_auto_vacuum(conn) == _AUTO_VACUUM_INCREMENTAL:
            self._auto_vacuum_pending = False
            logger.info(
                "audit db %s migrated to incremental auto-vacuum", self._db_path)
            return True
        # VACUUM reported success but the header did not change: retry later
        # rather than pretending this store can reclaim.
        self._auto_vacuum_next_attempt = now + cfg["retry_sec"]
        return False

    def _reclaim_freed_pages(self, conn=None) -> None:
        """Hand freed pages back to the filesystem."""
        conn = conn if conn is not None else self._conn
        with self._lock:
            self._migrate_auto_vacuum(conn)
            try:
                if not conn.in_transaction:
                    # No-op if auto_vacuum is still NONE (legacy migration
                    # failed): the file then stops growing instead of shrinking.
                    # NB: without a page argument SQLite returns one row per
                    # freed page and performs the work lazily while stepping,
                    # so the result MUST be drained (a bare execute() would
                    # reclaim exactly one page and leave the rest in the
                    # freelist).
                    conn.execute("PRAGMA incremental_vacuum").fetchall()
            except sqlite3.Error:
                pass
            self._wal_truncate(conn)

    def _maybe_maintain_storage(self, conn=None) -> None:
        """Periodic bounded reclamation (throttled by the retention interval)."""
        conn = conn if conn is not None else self._conn
        try:
            with self._lock:
                if conn.in_transaction:
                    return
                free_pages = int(
                    conn.execute(
                        "PRAGMA freelist_count").fetchone()[0] or 0)
                # A legacy DB is only rewritten once there is something to
                # reclaim; this keeps an oversized store from being VACUUMed on
                # a plain append when nothing was ever deleted.
                if self._auto_vacuum_pending and free_pages:
                    self._migrate_auto_vacuum(conn)
                if free_pages:
                    try:
                        conn.execute(
                            "PRAGMA incremental_vacuum").fetchall()
                    except sqlite3.Error:
                        pass
                if free_pages or (
                        self._wal_bytes()
                        >= self._storage["wal_truncate_min_bytes"]):
                    self._wal_truncate(conn)
        except Exception:  # noqa: BLE001 - maintenance must never fail appends
            logger.warning(
                "audit storage maintenance failed on %s", self._db_path,
                exc_info=True)

    def _prune_once(self, conn=None) -> None:
        """Delete the oldest prefix (bounded) and record the retention floor.

        Runs under the append lock in its OWN transaction so the floor row and
        the DELETE can never disagree: a crash either leaves the prefix intact
        or leaves both the prefix and its floor anchor removed.

        ``conn`` defaults to the shared write connection; the background
        pruner passes its own short-lived connection (see
        :meth:`_open_worker_connection`) so the pass never touches a
        connection another thread may close.
        """
        conn = conn if conn is not None else self._conn
        with self._lock:
            try:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    cut, floor, _tail = self._retention_plan(conn)
                    if cut <= floor:
                        conn.commit()
                        return
                    anchor = conn.execute(
                        "SELECT event_hash, link_hash FROM audit_events "
                        "WHERE seq = ?", (cut,)).fetchone()
                    if anchor is None:
                        # Never silent: a stalled prune is retained
                        # evidence plus unbounded growth, and ready
                        # must not be the only place it is invisible.
                        logger.warning(
                            "audit retention prune stalled on %s: cut "
                            "seq %s has no anchor row; evidence retained",
                            self._db_path, cut)
                        conn.rollback()
                        return
                    deleted = conn.execute(
                        "DELETE FROM audit_events WHERE seq <= ?",
                        (cut,)).rowcount
                    # Checkpoints are DERIVED data. Once a checkpoint's whole
                    # range is pruned it can no longer be recomputed, so it
                    # must not masquerade as still-verifiable coverage.
                    # The bound is on end_seq, not start_seq: a checkpoint
                    # whose start fell below the floor still covers live
                    # events (cut+1 .. end_seq), and deleting it would open
                    # a hole the incremental verifier could never close --
                    # R3 blocker (8991): a gap-fill checkpoint starts at
                    # floor+1 by construction, so a start_seq bound deletes
                    # it within minutes of writing it and /v1/ready stays
                    # "broken" forever.
                    conn.execute(
                        "DELETE FROM verification_checkpoints "
                        "WHERE end_seq <= ?", (cut,))
                    conn.execute(
                        """UPDATE retention_state SET
                               pruned_through_seq = ?,
                               pruned_through_hash = ?,
                               pruned_through_link_hash = ?,
                               pruned_events = pruned_events + ?,
                               pruned_at = ?
                           WHERE id = 1""",
                        (cut, anchor[0], anchor[1], int(deleted or 0),
                         time.time()))
                    tail_row = conn.execute(
                        "SELECT last_seq, last_hash FROM chain_state "
                        "WHERE id = 1").fetchone()
                    conn.commit()
                except Exception:
                    try:
                        conn.rollback()
                    except Exception:  # noqa: BLE001
                        pass
                    raise
            except Exception:
                raise
            # External witness: the floor just committed must also exist
            # OUTSIDE the DB file set, or quarantine/replace/rollback of
            # the DB takes the only copy of the anchor with it.
            self._append_retention_anchor(
                "retention_prune", cut, anchor[0], anchor[1],
                int(tail_row[0]) if tail_row else cut,
                tail_row[1] if tail_row else anchor[0])
            # Hand freed pages back to the filesystem.
            # On a legacy DB whose one-time VACUUM migration has not succeeded
            # yet, incremental_vacuum is a no-op: the file then stops growing
            # instead of shrinking (never silently claims reclaimed space).
            self._reclaim_freed_pages(conn)

    def verify_integrity(self) -> Tuple[bool, int]:
        """Verify the integrity of the audit event hash chain.

        Checks performed per Definition Lock section 113:
        1. Chain linkage: each event's prev_event_hash equals the
           previous event's event_hash (first event has none).
        2. Sequence continuity: seq numbers increment by exactly one.
        3. Content integrity: each event's stored hash is recomputed
           from its stored fields (outcome, details, ...) and compared,
           so tampering with content is detected.
        4. Tail integrity: the chain_state anchor (last seq/hash) must
           match the last stored event, so deleting the newest events
           is detected.

        Returns:
            (is_integrity_ok, total_events)
        """
        # Verification runs on a DEDICATED read-only snapshot connection, NOT
        # under the append lock.
        #
        # It used to hold self._lock -- the same lock every append needs -- for
        # the whole scan, which is a full fetchall() at ~23 us/row (measured).
        # On the production-sized store (317,383 rows) that is ~7-8 seconds in
        # which no HIGH/CRITICAL governed action can be recorded, because the
        # mandatory-evidence path needs that lock; at ten million rows it is
        # minutes. Reading a committed snapshot instead costs nothing and is
        # what an auditor actually wants: a consistent point-in-time view.
        self._ensure_connection()
        conn = self._open_snapshot()
        if conn is None:
            # A read-only handle cannot recover a WAL that needs recovery, so
            # fall back to the shared connection (correct, but blocking).
            with self._lock:
                try:
                    result = self._verify_integrity_on(self._conn)
                except sqlite3.ProgrammingError as exc:
                    if not _is_closed_connection_error(exc):
                        raise
                    self._reopen()
                    result = self._verify_integrity_on(self._conn)
            return self._gate_on_external_anchor(result)
        try:
            result = self._verify_integrity_on(conn)
        except sqlite3.DatabaseError as exc:
            # Clear classified error, never a silent ok: corruption codes
            # are AuditCorruptionError, transient I/O codes AuditIOError
            # (an I/O fault is not evidence of corruption).
            code = _primary_sqlite_code(exc)
            if code in _CORRUPTION_SQLITE_CODES:
                conn.close()
                with self._lock:
                    self._handle_storage_corruption(code, exc)
            if code in _TRANSIENT_SQLITE_CODES:
                raise AuditIOError(
                    f"audit verify_integrity hit a transient I/O fault "
                    f"({_SQLITE_CODE_NAMES.get(code, code)}) on "
                    f"{self._db_path}; evidence NOT quarantined."
                ) from exc
            raise
        finally:
            conn.close()
        return self._gate_on_external_anchor(result)

    def _gate_on_external_anchor(
            self, result: Tuple[bool, int]) -> Tuple[bool, int]:
        """Refuse fake-green when the DB contradicts its external anchor.

        The in-DB chain can verify perfectly against itself after a
        rollback/swap; the out-of-DB retention anchor is what catches it.
        ``mismatch``/``corrupt`` therefore fail verification. ``unknown``
        (no witness yet) and ``anchor_behind`` do not fail the chain check
        itself -- they are surfaced as evidence gaps in get_stats, not
        silently presented as verified.
        """
        ok, checked = result
        if not ok:
            return result
        status = self.retention_anchor_status()
        if status["status"] in ("mismatch", "corrupt"):
            logger.warning(
                "audit verify_integrity refused fake-green on %s: "
                "external retention anchor %s: %s",
                self._db_path, status["status"], status.get("reason"))
            return False, checked
        return result

    def chain_key_profile(self) -> Dict[str, Any]:
        """当前密钥状态 + 是否存在带密钥事件（不含密钥本身）。

        这是“恢复后到底能不能校验”的唯一判据：库里有 HMAC 事件、本机却
        没有对应密钥 -> ``degraded=True``，只能做结构检查。
        """
        key_status = _chain_key.status()
        key_mode = _chain_key.key_mode()
        keyed = 0
        total = 0
        max_seq = 0
        first_keyed_seq = 0
        last_unkeyed_seq = 0
        key_epoch: Optional[int] = None
        unkeyed_after_epoch = 0
        conn = self._open_snapshot()
        try:
            handle = conn if conn is not None else self._conn
            row = handle.execute(
                "SELECT COUNT(*), "
                "COALESCE(SUM(CASE WHEN hash_alg = ? THEN 1 ELSE 0 END), 0), "
                "COALESCE(MIN(CASE WHEN hash_alg = ? THEN seq END), 0), "
                "COALESCE(MAX(CASE WHEN hash_alg <> ? THEN seq END), 0), "
                "COALESCE(MAX(seq), 0) "
                "FROM audit_events",
                (_chain_key.HMAC_ALG, _chain_key.HMAC_ALG, _chain_key.HMAC_ALG),
            ).fetchone()
            if row:
                total, keyed = int(row[0]), int(row[1])
                first_keyed_seq = int(row[2] or 0)
                last_unkeyed_seq = int(row[3] or 0)
                max_seq = int(row[4] or 0)
            epoch_row = handle.execute(
                "SELECT enabled_from_seq FROM chain_key_state WHERE id = 1"
            ).fetchone()
            if epoch_row:
                key_epoch = int(epoch_row[0])
                unkeyed_after_epoch = int(handle.execute(
                    "SELECT COUNT(*) FROM audit_events "
                    "WHERE seq >= ? AND hash_alg <> ?",
                    (key_epoch, _chain_key.HMAC_ALG),
                ).fetchone()[0] or 0)
        except sqlite3.Error:
            keyed = 0
            total = 0
        finally:
            if conn is not None:
                conn.close()

        # ``hash_alg`` 不在签名负载里（见 hashutil.event_payload），所以拿到库
        # 写权限的人可以把整条链（或密钥链之后的部分）翻成 ``sha256`` 再重算，
        # 无密钥校验依然全绿。两种情况都必须暴露成“无法用密钥证明”，而不是
        # 绿灯：``keyed == 0`` 是整链降级/旧库；密钥链之后出现无密钥行是局部
        # 降级（后者也可能是运维显式关掉密钥模式，因此同样按“降级”而非“篡改”
        # 报告，颜色是琥珀而不是红）。
        unkeyed_after_keyed = (
            keyed > 0 and last_unkeyed_seq > first_keyed_seq
        )
        # 起点标记是“降级后再等一条正常追加就洗白”的补丁：标记之后必须全是
        # 带密钥行，否则就是降级（哪怕现在有新的带密钥尾巴把 keyed>0 凑出来）。
        epoch_breached = key_epoch is not None and (
            unkeyed_after_epoch > 0
            or (keyed == 0 and max_seq >= key_epoch)
        )
        missing_epoch = keyed > 0 and key_epoch is None
        reason = None
        message = None
        if keyed and key_status in ("missing", "unreadable"):
            reason = "chain_key_missing" if key_status == "missing" else "chain_key_unreadable"
            message = "缺少校验密钥，完整性只能做结构检查"
        elif epoch_breached:
            reason = "chain_key_downgraded"
            message = (
                "密钥链起点之后出现了无密钥记录，完整性无法用密钥证明"
                "（可能被降级重算）"
            )
        elif missing_epoch:
            reason = "chain_key_downgraded"
            message = (
                "带密钥记录缺少起点标记，完整性无法用密钥证明"
                "（标记可能被删除）"
            )
        elif unkeyed_after_keyed:
            reason = "chain_key_downgraded"
            message = (
                "密钥链之后出现了无密钥记录，完整性无法用密钥证明"
                "（可能被降级重算）"
            )
        elif total and not keyed and key_mode == "on":
            # 密钥模式开着，库里却一条 HMAC 事件都没有：可能是旧库、被整链降级，
            # 也可能是本机密钥根本不可用（写入时建不出来）。三种都不能给绿灯。
            if key_status == "available":
                reason = "chain_key_downgraded"
                message = (
                    "库中没有带密钥的记录，完整性无法用密钥证明"
                    "（可能是旧库或被降级）"
                )
            else:
                reason = (
                    "chain_key_missing" if key_status == "missing"
                    else "chain_key_unreadable"
                )
                message = "缺少校验密钥，完整性只能做结构检查"

        # 第三种（非降级）状态：旧版本写入的无密钥前缀 + 升级后的带密钥尾巴。
        # 这正是所有 0.1.0 老用户升级后的真实形态：尾巴能用密钥证明，前缀只能
        # 做结构检查（拿到写权限的人可以重算前缀并顺手改掉边界 link_hash，密钥
        # 保护不到它）。既不能说“完好”，也不能说“损坏”。
        partial = reason is None and keyed > 0 and keyed < total
        partial_message = None
        if partial:
            partial_message = (
                f"部分可证明：前 {total - keyed} 条是升级前写入的无密钥记录，"
                f"只能做结构检查；从第 {first_keyed_seq} 条起可用密钥证明未被改写"
            )

        return {
            "status": key_status,
            "mode": key_mode,
            "keyed_events": keyed,
            "total_events": total,
            "key_epoch_seq": key_epoch,
            "degraded": reason is not None,
            "degraded_reason": reason,
            "message": message,
            "partial": partial,
            "partial_message": partial_message,
        }

    def verify_structure_only(self) -> Tuple[bool, int]:
        """只查结构（序号、prev 链接、尾锚点），不重算密码学哈希。

        仅在密钥缺失时使用：明确告诉调用方“这不是完整校验”。
        """
        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                return self._verify_integrity_on(self._conn, skip_crypto=True)
        try:
            return self._verify_integrity_on(conn, skip_crypto=True)
        finally:
            conn.close()

    def retention_policy(self) -> Dict[str, Any]:
        """当前生效的保留策略（供界面/文档如实展示，不猜默认值）。

        Includes the live floor state: a verify result over the
        retained suffix must not read as a full-chain verdict, so the
        pruned prefix size travels with the policy wherever the
        gateway surfaces it.
        """
        cfg = dict(self._retention)
        cfg["interval"] = int(cfg.get("interval") or 0)
        cfg["pruned_through_seq"] = 0
        cfg["pruned_events"] = 0
        try:
            def _floor(conn):
                row = conn.execute(
                    "SELECT pruned_through_seq, pruned_events "
                    "FROM retention_state WHERE id = 1").fetchone()
                return row
            row = self._read_only(_floor)
            if row:
                cfg["pruned_through_seq"] = int(row[0] or 0)
                cfg["pruned_events"] = int(row[1] or 0)
        except Exception:  # noqa: BLE001 - policy display must not raise
            logger.warning(
                "audit retention floor unreadable on %s", self._db_path,
                exc_info=True)
        return cfg

    def duplicate_seq_count(self) -> int:
        """Count rows that share a ``seq`` with another row (RCA-1 fork metric).

        A healthy audit chain has every ``seq`` unique, so this count MUST be
        zero. The figure returned is ``total_rows - distinct_seqs`` -- the
        number of "extra" rows beyond the first occurrence of each seq -- which
        is exactly what :meth:`_verify_integrity_on` increments in its explicit
        fork detection (``dup_seq``).

        This is an independent, precise signal used by the fail-closed live-DB
        no-fork monitor (F6) and by tests that inject a forked chain. It runs on
        a dedicated read-only snapshot and never modifies the store.
        """
        def _count(conn) -> int:
            row = conn.execute(
                "SELECT COUNT(*) - COUNT(DISTINCT seq) FROM audit_events"
            ).fetchone()
            return int(row[0]) if row else 0

        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                return _count(self._conn)
        try:
            return _count(conn)
        finally:
            conn.close()

    def _open_snapshot(self) -> Optional[sqlite3.Connection]:
        """Open a private read-only connection, or None if that is impossible.

        The connection is returned with ONE read snapshot already pinned, so
        every read a caller performs through it -- tail seq, event rows,
        checkpoints, coverage -- comes from the same consistent point in time.
        Pinning here rather than per-caller is deliberate: the read entry
        points (verify_integrity / verify_segment / verify_incremental /
        audit_checkpoints / recompute_checkpoint / verification_coverage) each
        issue several SELECTs, and without a pinned snapshot each SELECT gets
        its own -- which is how a healthy chain gets reported broken.
        """
        self._rebind_to_env_if_changed()
        try:
            conn = connect_sqlite_readonly(
                self._db_path, timeout=_SQLITE_BUSY_TIMEOUT_SEC,
                busy_timeout_ms=int(_SQLITE_BUSY_TIMEOUT_SEC * 1000))
            try:
                conn.execute("BEGIN DEFERRED")
            except sqlite3.Error:
                # Degrade to the old per-statement behaviour rather than
                # refusing to read at all; closing still cleans up.
                pass
            return conn
        except (sqlite3.Error, ValueError):
            return None

    def _read_only(self, fn):
        """Run ``fn(conn)`` against a private pinned snapshot.

        Falls back to the shared connection under the append lock only when
        a read-only handle cannot be opened at all. A corruption fault on
        either handle runs the recovery state machine (quarantine only on
        integrity confirmation, live connection left behind) and raises
        AuditCorruptionError for THIS read; the next read works on the
        restored/segmented store. Transient I/O raises AuditIOError and
        never quarantines. A closed handle self-heals once.
        """
        self._rebind_to_env_if_changed()
        self._ensure_connection()
        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                try:
                    return fn(self._conn)
                except sqlite3.ProgrammingError as exc:
                    if not _is_closed_connection_error(exc):
                        raise
                    self._reopen()
                    return fn(self._conn)
                except sqlite3.DatabaseError as exc:
                    self._disposition_read_fault(exc)
        try:
            return fn(conn)
        except sqlite3.DatabaseError as exc:
            conn.close()
            conn = None
            self._disposition_read_fault(exc)
        finally:
            if conn is not None:
                conn.close()

    def _disposition_read_fault(self, exc):
        """Classify a read-path DatabaseError; always raises."""
        code = _primary_sqlite_code(exc)
        if code in _CORRUPTION_SQLITE_CODES:
            with self._lock:
                self._handle_storage_corruption(code, exc)
        if code in _TRANSIENT_SQLITE_CODES:
            raise AuditIOError(
                f"audit read hit a transient I/O fault "
                f"({_SQLITE_CODE_NAMES.get(code, code)}); evidence NOT "
                f"quarantined db={self._db_path}") from exc
        raise exc

    @staticmethod
    def _begin_read_transaction(conn) -> bool:
        """Pin one read snapshot. True if WE opened it and must close it.

        Written as raw SQL rather than relying on the driver's implicit
        transaction handling, because python's sqlite3 in legacy autocommit
        mode only opens a transaction for DML -- two bare SELECTs would get
        two different snapshots, which is exactly the bug this prevents.
        """
        try:
            if getattr(conn, "in_transaction", False):
                return False
            conn.execute("BEGIN DEFERRED")
            return True
        except sqlite3.Error:
            # A read-only or already-transactional connection is a legitimate
            # state; failing to pin the snapshot degrades to the old behaviour
            # rather than breaking verification outright.
            return False

    @staticmethod
    def _end_read_transaction(conn) -> None:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass

    def _verify_integrity_locked(self) -> Tuple[bool, int]:
        """Deprecated: kept for callers that already hold the append lock."""
        return self._verify_integrity_on(self._conn)

    @staticmethod
    def _verify_integrity_on(
        conn, *, skip_crypto: bool = False
    ) -> Tuple[bool, int]:
        """Verify the chain over an explicit connection. See verify_chain_integrity.

        Declared a ``staticmethod`` deliberately: it never touches instance
        state, so it can be invoked as ``AuditStore._verify_integrity_on(conn)``
        by callers that must NOT construct an AuditStore (constructing one runs
        ``_init_db``, which issues and COMMITS DDL -- see
        :func:`verify_chain_integrity`). Existing ``self._verify_integrity_on(...)``
        call sites keep working unchanged.
        """
        # The event scan and the tail anchor MUST be read from one read
        # snapshot. Without an explicit transaction, SQLite gives each SELECT
        # its own snapshot, so an append committing between the two makes the
        # scan end at seq N while the anchor already says N+1 -- a perfectly
        # healthy chain reported as broken, which under the mandatory-evidence
        # fail-closed gate denies every HIGH/CRITICAL action.
        began = AuditStore._begin_read_transaction(conn)
        try:
            rows = conn.execute(
                "SELECT seq, event_id, event_type, principal_id, scope, "
                "timestamp, correlation_id, outcome, details, event_hash, "
                "prev_event_hash, hash_alg, link_hash FROM audit_events "
                "ORDER BY seq ASC, rowid ASC"
            ).fetchall()

            state = conn.execute(
                "SELECT last_seq, last_hash, last_link_hash FROM chain_state "
                "WHERE id = 1"
            ).fetchone()
            try:
                retention = conn.execute(
                    "SELECT pruned_through_seq, pruned_through_hash, "
                    "pruned_through_link_hash FROM retention_state WHERE id = 1"
                ).fetchone()
            except sqlite3.Error:
                # Databases created before retention existed have no row.
                retention = None
        finally:
            if began:
                AuditStore._end_read_transaction(conn)

        # Malformed anchor/floor types fail closed as broken, never as
        # a crash the caller might read as inconclusive-green.
        if retention and retention[0] is not None and (
                not isinstance(retention[0], int)
                or isinstance(retention[0], bool) or retention[0] < 0):
            return False, len(rows)
        if state is not None and (
                not isinstance(state[0], int)
                or isinstance(state[0], bool) or state[0] < 0):
            return False, len(rows)
        floor = int(retention[0] or 0) if retention else 0
        floor_hash = retention[1] if retention else None
        floor_link = retention[2] if retention else None

        if not rows:
            # Empty log: valid only if the anchor agrees that nothing was
            # ever logged (or points at zero events). With a retention floor
            # it must agree that everything UP TO THE FLOOR was pruned.
            if floor > 0:
                if state is None:
                    return False, 0
                anchor_link = state[2] if len(state) > 2 else None
                return (
                    int(state[0]) == floor
                    and state[1] == floor_hash
                    and anchor_link == floor_link
                ), 0
            if state is not None and state[0] > 0:
                return False, 0
            return True, 0

        total = len(rows)
        broken = 0
        dup_seq = 0
        # The retained suffix accumulates from the retention anchor, not from
        # a fabricated None: event P+1's link_hash was computed over link(P).
        running_link: Optional[str] = floor_link

        for i, row in enumerate(rows):
            (seq, event_id, event_type, principal_id, scope, timestamp,
             correlation_id, outcome, details_json, event_hash,
             prev_event_hash, row_hash_alg, stored_link) = row

            # 1. Chain linkage to the previous event
            if i == 0:
                # The first retained event must link to the retention floor
                # (prev=None only when nothing was pruned) and its seq must be
                # exactly floor+1 -- otherwise a whole prefix was silently
                # dropped without a floor record.
                if seq != floor + 1:
                    broken += 1
                if prev_event_hash != floor_hash:
                    broken += 1
            else:
                prev_row = rows[i - 1]
                # Subsequent events must reference previous event's hash
                if prev_event_hash != prev_row[9]:
                    broken += 1
                # 2. Sequence numbers must be contiguous AND unique.
                # A duplicate seq is the RCA-1 fork signature: concurrent
                # writers assigned the same sequence number because seq
                # allocation was not atomic under a single-writer fence. Detect
                # it explicitly and count it on its own branch so a recurrence
                # is visible and the broken count is deterministic (the scan is
                # now ordered by ``seq ASC, rowid ASC`` -- a stable tie-break),
                # rather than being silently folded into the contiguity check.
                # A gap (seq skipping a value) is a different failure and is
                # counted on its own branch below.
                if seq == prev_row[0]:
                    dup_seq += 1
                    broken += 1
                    logger.error(
                        "audit chain fork signature: duplicate seq=%s "
                        "(event_id=%s) -- RCA-1 concurrency defect",
                        seq, event_id,
                    )
                elif seq != prev_row[0] + 1:
                    broken += 1

            # 3. Content integrity: recompute the canonical hash from
            # the stored fields and compare with the stored hash.
            # P0-8c: NO default fallback. A row that declares no algorithm is
            # UNVERIFIED -- it is counted broken rather than silently being
            # read as the default algorithm.
            declared_alg = row_hash_alg
            if not skip_crypto:
                if not declared_alg:
                    logger.error(
                        "audit event %s carries no hash_alg declaration; this row "
                        "is UNVERIFIED and is counted as broken rather than "
                        "assuming %s", event_id, DEFAULT_HASH_ALG,
                    )
                    broken += 1
                    continue
                if declared_alg not in HASH_ALGORITHMS:
                    # An event whose algorithm this build cannot perform is not
                    # "probably fine" -- it is unverifiable, and unverifiable must
                    # never be read as verified (PHASE 3.6 / A5, fail-closed).
                    logger.error(
                        "audit event %s declares hash algorithm %r, which this "
                        "build cannot verify; counting it as broken rather than "
                        "assuming a default algorithm", event_id, declared_alg,
                    )
                    broken += 1
                    continue
                try:
                    details = json.loads(details_json) if details_json else {}
                    reconstructed = AuditEvent(
                        event_id=event_id,
                        event_type=AuditEventType(event_type),
                        principal_id=principal_id,
                        scope=AuditScope(scope),
                        timestamp=timestamp,
                        correlation_id=correlation_id,
                        outcome=outcome,
                        details=details,
                        hash_alg=declared_alg,
                    )
                    if reconstructed.compute_hash() != event_hash:
                        broken += 1
                except (ValueError, KeyError):
                    # Corrupted enum value or malformed details JSON
                    broken += 1

                # 5. Cumulative commitment (C2). A row written before C2 has no
                # link_hash and is simply skipped -- but skipping breaks the
                # running accumulation, so any row AFTER a gap is checked against
                # a fresh start and will mismatch if the history was edited. The
                # tail comparison below catches the case where only the newest
                # link_hash values were stripped.
                if stored_link is None:
                    running_link = None
                else:
                    try:
                        expected_link = _verification.link_hash(
                            running_link, event_hash, declared_alg)
                    except ValueError:
                        broken += 1
                        expected_link = None
                    if expected_link is not None and expected_link != stored_link:
                        broken += 1
                    running_link = stored_link
            elif stored_link is not None:
                # 结构模式：只推进链接指针，不做密码学校验。
                running_link = stored_link

        # 4. Tail integrity: the anchor must match the last stored event.
        # A missing anchor over present rows is broken, not skipped:
        # deleting chain_state plus the newest events otherwise
        # verified clean (residual-C probe).
        if state is None:
            broken += 1
        else:
            if state[0] != rows[-1][0] or state[1] != rows[-1][9]:
                broken += 1
            # The anchor's cumulative hash must agree with the tail's. Without
            # this, stripping link_hash from the newest rows would go
            # undetected (they would merely look like "pre-C2" rows).
            tail_link = rows[-1][12]
            anchor_link = state[2] if len(state) > 2 else None
            if (tail_link is None) != (anchor_link is None):
                broken += 1
            elif tail_link is not None and tail_link != anchor_link:
                broken += 1

        is_ok = broken == 0
        return is_ok, total

    # ------------------------------------------------------------------ #
    # C2 — segmented / incremental verification
    # ------------------------------------------------------------------ #
    def link_hash_at(self, seq: int) -> Optional[str]:
        """Stored cumulative link hash as of `seq` (None before any event).

        Convenience for callers that want to anchor a segment. It reads a
        stored value, so it is a *pointer*, never a proof -- use
        :meth:`verify_segment` for that.
        """
        if seq <= 0:
            return None
        row = self._conn.execute(
            "SELECT link_hash FROM audit_events WHERE seq = ?", (seq,)
        ).fetchone()
        return row[0] if row else None

    def verify_segment(self, start_seq: int, end_seq: int,
                       start_link_hash: Optional[str] = None) -> dict:
        """Recompute every event in [start_seq, end_seq] from raw storage.

        Trusts nothing: no checkpoint, no chain_state row, no cached value.
        If ``start_link_hash`` is omitted it is read from the previous event --
        from the SAME snapshot the range is verified against, so a concurrent
        (or later-rolled-back) append cannot make the result unreproducible.
        It is still only a pointer: the range itself is always fully recomputed,
        and ``anchor_source``/``rooted_at_genesis`` say what it proves.
        """
        # An anchor we read ourselves is a POINTER, not a proof. Label it so a
        # caller can never mistake "this range re-derives" for "the history
        # behind this range was proven".
        auto_anchor = start_link_hash is None and start_seq > 1
        anchor_source = (
            _verification.ANCHOR_STORED if auto_anchor else None)

        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                if auto_anchor:
                    start_link_hash = self.link_hash_at(start_seq - 1)
                return _verification.verify_segment(
                    self._conn, start_seq, end_seq, start_link_hash,
                    anchor_source=anchor_source).as_dict()
        try:
            if auto_anchor:
                row = conn.execute(
                    "SELECT link_hash FROM audit_events WHERE seq = ?",
                    (start_seq - 1,),
                ).fetchone()
                start_link_hash = row[0] if row else None
            return _verification.verify_segment(
                conn, start_seq, end_seq, start_link_hash,
                anchor_source=anchor_source).as_dict()
        finally:
            conn.close()

    def verify_incremental(self, max_events: Optional[int] = None) -> dict:
        """Verify only the events appended since the last checkpoint.

        Cost is proportional to the NEW events, not to the history -- that is
        the entire point of C2.

        Read the result honestly:

        * ``segment_verified``  — the newly appended events re-verify.
        * ``rooted_at_genesis`` — the anchor traces back to seq 1 through an
          unbroken cover of checkpoints.

        An incremental run that is not rooted at genesis has NOT verified the
        whole chain; it has verified a suffix against a checkpoint. Reporting
        those two as "verified" is exactly the error this API exists to
        prevent -- a correct checkpoint does not make the history correct.
        """
        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                kind, payload = self._verify_incremental_on(self._conn, max_events)
                return self._finish_incremental(kind, payload)
        try:
            kind, payload = self._verify_incremental_on(conn, max_events)
        finally:
            # The snapshot MUST be closed before the checkpoint write in
            # _finish_incremental: under DELETE mode a snapshot reader holds
            # SHARED and blocks the writer's commit, so writing while the
            # snapshot is open deadlocks every retry against busy_timeout
            # (charter decision 2 regression -- WAL readers never blocked
            # the writer, DELETE readers do; see _verify_incremental_on).
            conn.close()
        return self._finish_incremental(kind, payload)

    def _finish_incremental(self, kind: str, payload) -> dict:
        """Persist the checkpoint (if any) and finish the incremental result.

        Runs with NO snapshot connection open. The checkpoint write must
        never run while a reader holds the database. Rooted checks use
        fresh connections, as before.
        """
        if kind == "done":
            return payload
        segment = payload["segment"]
        new_id = None
        if segment.verified:
            # Written only AFTER the segment verified, and only as derived
            # data: it can always be recomputed from the events themselves.
            new_id = self._write_checkpoint(segment, method=payload["write_method"])

        # Rooted means "covered from the chain floor through the tail we just
        # verified". It must be read AFTER the checkpoint write and from a
        # FRESH connection: the verification connection is pinned to a
        # snapshot from before the write, so asking it would report the new
        # checkpoint as missing.
        #
        # Two distinct claims, deliberately not merged (D-4):
        #   rooted_at_genesis / rooted_at_retention_floor -- the whole TABLE
        #     TAIL is covered. A capped pass must report False here, otherwise
        #     "verified through 45 of 70" would masquerade as "chain verified".
        #   rooted_through_verified -- the range this pass actually re-derived
        #     is anchored to the floor. This is what lets a capped pass be
        #     USED (and continued next call) instead of falling back to a
        #     full 20k-row rescan on every request.
        rooted_floor_full = self._rooted_at(payload["tail_seq"], payload["floor"])
        rooted_verified = rooted_floor_full
        if payload["truncated"] and not rooted_verified:
            rooted_verified = self._rooted_at(payload["end_seq"], payload["floor"])
        return _verification.IncrementalResult(
            segment_verified=segment.verified,
            rooted_at_genesis=(payload["floor"] == 0 and rooted_floor_full),
            from_seq=payload["start_seq"], to_seq=payload["end_seq"],
            events_checked=segment.event_count,
            anchor_checkpoint_id=payload["anchor_id"], new_checkpoint_id=new_id,
            failures=segment.failures, anchor_source=payload["anchor_source"],
            retention_floor_seq=payload["floor"],
            rooted_at_retention_floor=rooted_floor_full,
            tail_seq=int(payload["tail_seq"]), complete=not payload["truncated"],
            pending_events=payload["pending"],
            rooted_through_verified=bool(rooted_verified),
        ).as_dict()

    def _verify_incremental_on(self, conn, max_events: Optional[int]) -> tuple:
        """Plan one incremental verification pass on a snapshot connection.

        Returns ("done", result-dict) when nothing needs writing (the
        already-covered early return), or ("write", plan) with the verified
        segment and the context _finish_incremental needs to persist the
        checkpoint and finish the result. The checkpoint is NEVER written
        here: this runs while the caller holds a snapshot open, and under
        DELETE mode that snapshot blocks the writer's commit (see
        verify_incremental).
        """
        row = conn.execute(
            "SELECT last_seq FROM chain_state WHERE id = 1").fetchone()
        if row and (not isinstance(row[0], int)
                    or isinstance(row[0], bool)):
            raise ValueError(
                f"chain_state tail is not an integer: {row[0]!r}")
        tail_seq = row[0] if row else 0

        floor, floor_hash, floor_link = self._retention_state(conn)
        ckpt = _verification.latest_checkpoint(conn)
        # A checkpoint whose range sits at or below the retention floor cannot
        # anchor the retained suffix: its events were deleted by policy.
        # A future/malformed/forged registration must not anchor either:
        # anchoring on (1, 999999) suppressed incremental verification
        # forever. Ignoring it re-derives from the floor instead --
        # recomputation, not trust. (A binding-valid imported
        # checkpoint still anchors and stays unrooted, per prior ruling.)
        if ckpt is not None:
            valid_ids = {r[0] for r in _verification.valid_checkpoints(
                conn, floor, floor_link)[0]}
            if not isinstance(ckpt[2], int) or isinstance(ckpt[2], bool) \
                    or ckpt[2] <= floor or ckpt[2] > tail_seq \
                    or ckpt[0] not in valid_ids:
                ckpt = None
        write_method = "incremental" if ckpt is not None else "full"
        if ckpt is None:
            # Anchor on the valid coverage frontier when one exists
            # (e.g. an invalid future row is latest by end_seq, but a
            # real checkpoint already covers the prefix): re-deriving
            # from genesis every tick would make the forged row a
            # permanent full-scan tax.
            frontier = _verification.coverage_frontier(
                conn, tail_seq, floor, floor_link)
            anchor_row = None
            if frontier > floor:
                for valid_row in _verification.valid_checkpoints(
                        conn, floor, floor_link)[0]:
                    if valid_row[2] == frontier:
                        anchor_row = (valid_row[0], valid_row[4])
                        break
            if anchor_row is not None:
                anchor_id, start_seq, start_link = (
                    anchor_row[0], frontier + 1, anchor_row[1])
                anchor_source = _verification.ANCHOR_CHECKPOINT
                write_method = "incremental"
            else:
                start_seq, start_link, anchor_id = floor + 1, (
                    floor_link if floor > 0 else None), None
                anchor_source = (
                    _verification.ANCHOR_RETENTION if floor > 0
                    else _verification.ANCHOR_GENESIS)
        else:
            anchor_id, start_seq, start_link = ckpt[0], ckpt[2] + 1, ckpt[4]
            # The anchor is only "proven" if the checkpoint it came from is
            # itself reachable from the chain floor. Otherwise it is a stored
            # value and must be reported as such.
            anchor_end = ckpt[2]
            rooted_anchor = (
                _verification.coverage_frontier(
                    conn, anchor_end, floor, floor_link) >= anchor_end)
            anchor_source = (
                _verification.ANCHOR_CHECKPOINT if rooted_anchor
                else _verification.ANCHOR_STORED)
            if floor > 0 and not rooted_anchor:
                # R3 blocker fix (8991): retention can move the floor past
                # the start of the earliest surviving checkpoint, leaving a
                # hole between the floor and the latest checkpoint. Anchoring
                # on the latest checkpoint would extend the tail forever
                # without ever closing that hole, so /v1/ready reports
                # evidence_status="broken" ~always even though the raw chain
                # is intact and re-derivable. Anchor on the coverage
                # frontier instead: this tick fills the hole (bounded by
                # max_events, as usual) and later ticks extend the tail.
                # The floor>0 guard is load-bearing: with no retention floor
                # (floor==0) a gap means an untrusted/imported checkpoint,
                # which must stay unrooted -- only a policy-recorded floor
                # anchor may re-root a gap.
                frontier = _verification.coverage_frontier(
                    conn, tail_seq, floor, floor_link)
                if frontier == floor:
                    anchor_id, start_seq, start_link = (
                        None, floor + 1, floor_link)
                    anchor_source = _verification.ANCHOR_RETENTION
                    write_method = "gap-fill"
                else:
                    row = conn.execute(
                        "SELECT id, end_link_hash FROM verification_checkpoints "
                        "WHERE end_seq = ?", (frontier,)).fetchone()
                    if row is not None:
                        anchor_id, start_seq, start_link = (
                            row[0], frontier + 1, row[1])
                        anchor_source = _verification.ANCHOR_CHECKPOINT
                        write_method = "gap-fill"

        end_seq = tail_seq
        truncated = False
        if max_events is not None and end_seq - start_seq + 1 > max_events:
            end_seq = start_seq + max_events - 1
            truncated = True
        pending = max(0, int(tail_seq) - int(end_seq))

        if end_seq < start_seq:
            rooted_floor = _verification.rooted_at_genesis(
                conn, tail_seq, floor, floor_link)
            return ("done", _verification.IncrementalResult(
                segment_verified=True,
                rooted_at_genesis=(floor == 0 and rooted_floor),
                from_seq=start_seq, to_seq=end_seq, events_checked=0,
                anchor_checkpoint_id=anchor_id, new_checkpoint_id=None,
                failures=[], anchor_source=anchor_source,
                retention_floor_seq=floor,
                rooted_at_retention_floor=rooted_floor,
                tail_seq=int(tail_seq), complete=True, pending_events=0,
            ).as_dict())

        segment = _verification.verify_segment(
            conn, start_seq, end_seq, start_link, anchor_source=anchor_source)

        # The checkpoint write happens in _finish_incremental, AFTER the
        # caller has closed this snapshot connection (see verify_incremental).
        return ("write", {
            "segment": segment,
            "write_method": write_method,
            "anchor_id": anchor_id,
            "anchor_source": anchor_source,
            "start_seq": start_seq,
            "end_seq": end_seq,
            "tail_seq": tail_seq,
            "floor": floor,
            "truncated": truncated,
            "pending": pending,
        })

    # ------------------------------------------------------------------ #
    # C2 — rolling re-verification
    # ------------------------------------------------------------------ #
    def verify_rolling(
        self,
        budget_events: int = _verification.DEFAULT_SEGMENT_EVENTS,
        max_age_sec: Optional[float] = None,
    ) -> dict:
        """Re-verify the least-recently-verified regions, within a budget.

        Why this has to exist: `verify_incremental` only ever looks at NEW
        events. A region that was verified once and then corrupted would
        therefore never be looked at again, and "verified" would slowly decay
        from a statement about the present into a statement about the day the
        checkpoint happened to be written. Rolling verification is what stops
        that decay: it keeps re-deriving old regions on a budget, oldest first.

        The budget is a work bound, not a correctness bound: a single region
        larger than the budget is still re-verified rather than skipped, and
        the result says so (`budget_exceeded`).

        Returns a dict with:
          * ``reverified``      — regions re-derived clean, now re-stamped;
          * ``failures``        — regions that no longer re-derive, each with
                                  the pinpointed seq values;
          * ``events_reverified``, ``budget_events``, ``budget_exceeded``;
          * ``remaining_stale`` — regions still awaiting a pass.
        """
        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                return self._verify_rolling_on(self._conn, budget_events,
                                               max_age_sec)
        try:
            floor, _floor_hash, _floor_link = self._retention_state(conn)
            queue = _verification.stale_checkpoints(
                conn, max_age_sec, floor_seq=floor)
        finally:
            conn.close()

        if not queue:
            return {
                "reverified": [], "failures": [], "events_reverified": 0,
                "budget_events": budget_events, "budget_exceeded": False,
                "remaining_stale": 0,
            }

        reverified: List[dict] = []
        failures: List[dict] = []
        used = 0
        exceeded = False

        for row in queue:
            (ckpt_id, start_seq, end_seq, start_link, end_link,
             _end_event_hash, event_count, _verified_at, _method) = row
            if used > 0 and used + event_count > budget_events:
                # Budget spent -- the rest waits for the next pass. Deferring
                # is allowed; pretending it was verified is not.
                break
            if event_count > budget_events:
                exceeded = True

            segment = self.verify_segment(start_seq, end_seq, start_link)
            used += segment["event_count"]
            entry = {
                "checkpoint_id": ckpt_id,
                "start_seq": start_seq,
                "end_seq": end_seq,
                "event_count": segment["event_count"],
                "failures": segment["failures"],
                "anchor_source": segment["anchor_source"],
            }
            if segment["verified"]:
                stamped = self._stamp_checkpoint(ckpt_id, end_link, event_count)
                entry["restamped"] = stamped
                reverified.append(entry)
            else:
                # Not deleted here: a failed re-derivation is EVIDENCE, and
                # discarding it would destroy the record of what was found.
                # `audit_checkpoints()` will keep reporting it as broken.
                entry["restamped"] = False
                failures.append(entry)

        remaining = len(queue) - len(reverified) - len(failures)
        return {
            "reverified": reverified,
            "failures": failures,
            "events_reverified": used,
            "budget_events": budget_events,
            "budget_exceeded": exceeded,
            "remaining_stale": remaining,
        }

    def _stamp_checkpoint(self, checkpoint_id: int, end_link_hash: str,
                          event_count: int) -> bool:
        """Re-stamp a checkpoint as re-verified now, guarded against movement."""
        try:
            return self._write_with_retry(
                lambda: self._attempt_stamp_checkpoint(
                    checkpoint_id, end_link_hash, event_count),
                name="_attempt_stamp_checkpoint",
            )
        except Exception as exc:
            record_audit_failure(self._db_path, kind="stamp_checkpoint", error=exc)
            raise

    def _attempt_stamp_checkpoint(self, checkpoint_id: int, end_link_hash: str,
                                  event_count: int) -> bool:
        try:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                stamped = _verification.refresh_checkpoint(
                    self._conn, checkpoint_id, end_link_hash, event_count)
                self._conn.commit()
                return stamped
            except Exception:
                self._conn.rollback()
                raise
        except Exception as exc:
            record_audit_failure(self._db_path, kind="stamp_checkpoint", error=exc)
            raise

    def verification_coverage(self) -> dict:
        """How much of the chain a genesis-rooted cover currently reaches.

        Numbers, not a verdict -- but the numbers include ``uncovered_events``
        and ``oldest_verified_at``, so "we have not re-derived this in N days"
        cannot be hidden behind a green light.
        """
        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                floor, _h, floor_link = self._retention_state(self._conn)
                return _verification.verification_coverage(
                    self._conn, floor, floor_link)
        try:
            floor, _h, floor_link = self._retention_state(conn)
            return _verification.verification_coverage(
                conn, floor, floor_link)
        finally:
            conn.close()

    def _rooted_at(self, upto_seq: int, floor_seq: int = 0) -> bool:
        """Coverage through `upto_seq`, read from a fresh snapshot.

        Fresh rather than the caller's pinned connection, because coverage is a
        statement about the derived state as it stands now -- including a
        checkpoint the caller just committed. ``floor_seq`` is the retention
        floor; coverage is then required from floor+1, not from genesis.
        """
        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                state_floor, _h, floor_link = self._retention_state(
                    self._conn)
                return _verification.rooted_at_genesis(
                    self._conn, upto_seq, floor_seq,
                    floor_link if state_floor == floor_seq else None)
        try:
            state_floor, _h, floor_link = self._retention_state(conn)
            return _verification.rooted_at_genesis(
                conn, upto_seq, floor_seq,
                floor_link if state_floor == floor_seq else None)
        finally:
            conn.close()

    def _write_checkpoint(self, segment, method: str) -> int:
        """Persist a derived checkpoint inside its own transaction."""
        return self._write_with_retry(
            lambda: self._attempt_write_checkpoint(segment, method),
            name="_attempt_write_checkpoint",
        )

    def _attempt_write_checkpoint(self, segment, method: str) -> int:
        try:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                new_id = _verification.write_checkpoint(
                    self._conn, segment.start_seq, segment.end_seq,
                    segment.start_link_hash, segment.end_link_hash,
                    segment.end_event_hash, segment.event_count, method,
                )
                floor, floor_hash, floor_link = self._retention_state(
                    self._conn)
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
            # Witness the verified checkpoint tail + current floor outside
            # the DB, so a later DB swap is detectable even before any
            # prune has happened.
            self._append_retention_anchor(
                "checkpoint", floor, floor_hash, floor_link,
                segment.end_seq, segment.end_event_hash)
            return new_id
        except Exception as exc:
            record_audit_failure(self._db_path, kind="write_checkpoint", error=exc)
            raise

    def audit_checkpoints(self) -> Tuple[bool, List[int]]:
        """Re-derive EVERY checkpoint from raw events.

        This is the operation that stops a checkpoint from becoming a second
        trust root: a checkpoint that cannot be recomputed from the evidence is
        discarded, never believed.
        """
        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                floor = self._retention_state(self._conn)[0]
                return _verification.audit_checkpoints(self._conn, floor)
        try:
            floor = self._retention_state(conn)[0]
            return _verification.audit_checkpoints(conn, floor)
        finally:
            conn.close()

    def recompute_checkpoint(self, checkpoint_id: int) -> bool:
        """True if one stored checkpoint still matches a recomputation."""
        conn = self._open_snapshot()
        if conn is None:
            with self._lock:
                return _verification.recompute_checkpoint(
                    self._conn, checkpoint_id)
        try:
            return _verification.recompute_checkpoint(conn, checkpoint_id)
        finally:
            conn.close()

    def invalidate_checkpoints_from(self, seq: int) -> int:
        """Drop derived checkpoints covering `seq` onwards.

        Called when an event at or after `seq` turns out to be wrong: the
        derived state that covered it is no longer true.
        """
        return self._write_with_retry(
            lambda: self._attempt_invalidate_checkpoints(seq),
            name="_attempt_invalidate_checkpoints",
        )

    def _attempt_invalidate_checkpoints(self, seq: int) -> int:
        try:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                n = _verification.discard_checkpoints_from(self._conn, seq)
                self._conn.commit()
                return n
            except Exception:
                self._conn.rollback()
                raise
        except Exception as exc:
            record_audit_failure(self._db_path, kind="invalidate_checkpoints", error=exc)
            raise

    def backfill_link_hashes(self) -> int:
        """Populate link_hash for rows written before C2 existed.

        One-time, O(n), and explicitly invoked -- it is never run implicitly.
        After it completes, the cumulative chain covers the whole history and
        segmented verification is available for it.
        """
        return self._write_with_retry(
            self._attempt_backfill_link_hashes,
            name="_attempt_backfill_link_hashes",
            continuous_lock=True,
        )

    def _attempt_backfill_link_hashes(self) -> int:
        # Why the append lock is held for the whole backfill, and why that is
        # correct rather than merely conservative: an appending writer derives
        # its link_hash from chain_state.last_link_hash, and during a backfill
        # that value is NULL or partial. Releasing the lock mid-backfill would
        # therefore let a concurrent append write a PERMANENTLY broken chain.
        # The operation is made fast (chunked executemany, one transaction)
        # instead of being made concurrent. Do not "optimise" the lock away.
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            rows = self._conn.execute(
                "SELECT seq, event_hash, hash_alg FROM audit_events "
                "ORDER BY seq ASC").fetchall()
            if not rows:
                self._conn.commit()
                return 0

            running = None
            batch: List[Tuple[str, int]] = []
            updated = 0
            for seq, event_hash, hash_alg in rows:
                running = _verification.link_hash(
                    running, event_hash, hash_alg or DEFAULT_HASH_ALG)
                batch.append((running, seq))
                if len(batch) >= _BACKFILL_CHUNK:
                    self._conn.executemany(
                        "UPDATE audit_events SET link_hash = ? WHERE seq = ?",
                        batch)
                    updated += len(batch)
                    batch.clear()
            if batch:
                self._conn.executemany(
                    "UPDATE audit_events SET link_hash = ? WHERE seq = ?",
                    batch)
                updated += len(batch)

            self._conn.execute(
                """INSERT INTO chain_state (id, last_seq, last_hash,
                    last_link_hash) VALUES (1, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET
                       last_link_hash = excluded.last_link_hash""",
                (rows[-1][0], rows[-1][1], running),
            )
            self._conn.commit()
            return updated
        except Exception:
            self._conn.rollback()
            raise

    def query_events(
        self,
        principal_id: Optional[str] = None,
        scope: Optional[AuditScope] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        outcome: Optional[str] = None,
        event_type: Optional[AuditEventType] = None,
        correlation_id: Optional[str] = None,
        limit: Optional[int] = None,
        reverse: bool = False,
        details_action: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Query audit events with filter support.

        Events can be filtered by correlation_id for correlation-aware
        querying (Definition Lock section 113). Returns list of event
        dicts ordered by the monotonic sequence number (ascending by
        default, descending when reverse=True).

        Reads from a pinned snapshot (never the write connection, never the
        append lock): a reader must not observe an uncommitted append, and it
        must not block the writer. An unbounded call is capped at
        ``_QUERY_EVENTS_MAX_ROWS`` so a dashboard or replay cannot drag the
        whole multi-million-row chain into memory.
        """
        cap = (
            _QUERY_EVENTS_MAX_ROWS
            if limit is None
            else min(int(limit), _QUERY_EVENTS_MAX_ROWS)
        )
        return self._read_only(
            lambda conn: self._query_events_on(
                conn,
                principal_id=principal_id,
                scope=scope,
                start_time=start_time,
                end_time=end_time,
                outcome=outcome,
                event_type=event_type,
                correlation_id=correlation_id,
                limit=cap,
                reverse=reverse,
                details_action=details_action,
            )
        )

    def count_events(
        self,
        principal_id: Optional[str] = None,
        scope: Optional[AuditScope] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        outcome: Optional[str] = None,
        event_type: Optional[AuditEventType] = None,
        correlation_id: Optional[str] = None,
        details_action: Optional[str] = None,
    ) -> int:
        """Count events matching the same filters as ``query_events``.

        ``query_events`` caps every read at ``_QUERY_EVENTS_MAX_ROWS``. A caller
        that renders "N of M" (dashboard analytics) therefore cannot infer M
        from ``len(list)`` -- it would silently undercount everything past the
        cap and report ``truncated=False`` forever. This runs the equivalent
        COUNT(*) on the same pinned snapshot, without loading any rows.
        """
        where, params = self._events_where(
            principal_id=principal_id,
            scope=scope,
            start_time=start_time,
            end_time=end_time,
            outcome=outcome,
            event_type=event_type,
            correlation_id=correlation_id,
            details_action=details_action,
        )
        return int(
            self._read_only(
                lambda conn: conn.execute(
                    "SELECT COUNT(*) FROM audit_events WHERE 1=1" + where, params
                ).fetchone()[0]
            )
        )

    @staticmethod
    def _events_where(
        principal_id: Optional[str] = None,
        scope: Optional[AuditScope] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        outcome: Optional[str] = None,
        event_type: Optional[AuditEventType] = None,
        correlation_id: Optional[str] = None,
        details_action: Optional[str] = None,
    ):
        """Build the shared ``AND ...`` filter clause for event queries/counts."""
        where = ""
        params = []

        if principal_id:
            where += " AND principal_id = ?"
            params.append(principal_id)

        if scope:
            where += " AND scope = ?"
            params.append(scope.value)

        if start_time is not None:
            where += " AND timestamp >= ?"
            params.append(start_time)

        if end_time is not None:
            where += " AND timestamp <= ?"
            params.append(end_time)

        if outcome:
            where += " AND outcome = ?"
            params.append(outcome)

        if event_type:
            where += " AND event_type = ?"
            params.append(event_type.value)

        if correlation_id:
            where += " AND correlation_id = ?"
            params.append(correlation_id)

        if details_action:
            # Action lives inside the details JSON; push the
            # filter into SQL (same json_extract form as
            # gateway/audit) so action-scoped counts do not
            # decay with unrelated ledger traffic.
            where += " AND json_extract(details, '$.action') = ?"
            params.append(details_action)

        return where, params

    def _query_events_on(
        self,
        conn,
        principal_id: Optional[str] = None,
        scope: Optional[AuditScope] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        outcome: Optional[str] = None,
        event_type: Optional[AuditEventType] = None,
        correlation_id: Optional[str] = None,
        limit: Optional[int] = None,
        reverse: bool = False,
        details_action: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = """SELECT event_id, event_type, principal_id, scope,
                   timestamp, correlation_id, outcome, details,
                   event_hash, prev_event_hash, hash_alg, seq, link_hash
                   FROM audit_events WHERE 1=1"""
        where, params = self._events_where(
            principal_id=principal_id,
            scope=scope,
            start_time=start_time,
            end_time=end_time,
            outcome=outcome,
            event_type=event_type,
            correlation_id=correlation_id,
            details_action=details_action,
        )
        query += where

        # Order by the monotonic sequence number so the result order is
        # deterministic even when timestamps tie.
        query += " ORDER BY seq DESC" if reverse else " ORDER BY seq ASC"

        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)

        cursor = conn.execute(query, params)
        results = []

        for row in cursor.fetchall():
            event_dict = {
                "event_id": row[0],
                "event_type": row[1],
                "principal_id": row[2],
                "scope": AuditScope(row[3]).value if isinstance(row[3], AuditScope) else row[3],
                "timestamp": row[4],
                "correlation_id": row[5],
                "outcome": row[6],
                "details": json.loads(row[7]) if row[7] else {},
                "event_hash": row[8],
                "prev_event_hash": row[9],
                # A5: the algorithm that produced event_hash. Without it on the
                # *read* surface the field would be write-only, and "what was
                # this verified with" would be unanswerable from the record --
                # which is the whole point of storing it.
                # P0-8c: report the declared algorithm verbatim. An absent
                # declaration must surface as None (UNVERIFIED), never as an
                # assumed default -- a reader must be able to tell the
                # difference between "sha256" and "nothing was declared".
                "hash_alg": row[10] if len(row) > 10 else None,
                # Receipt fields (Phase 1 item 2): a caller that holds an
                # event_id must be able to verify the row it points at
                # without a second lookup — seq pins the chain position,
                # link_hash pins the cumulative commitment. Additive keys;
                # readers that ignore them are unaffected.
                "seq": row[11] if len(row) > 11 else None,
                "link_hash": row[12] if len(row) > 12 else None,
            }
            results.append(event_dict)

        return results

    def get_event(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Get a single audit event by ID.

        Read from a pinned snapshot, never from the write connection: an
        uncommitted append must not be observable, because an event that is
        later rolled back is not part of the history.
        """
        row = self._read_only(lambda conn: conn.execute(
            """SELECT event_id, event_type, principal_id, scope,
               timestamp, correlation_id, outcome, details,
               event_hash, prev_event_hash, hash_alg, seq, link_hash
               FROM audit_events WHERE event_id = ?""",
            (event_id,),
        ).fetchone())
        if not row:
            return None

        return {
            "event_id": row[0],
            "event_type": row[1],
            "principal_id": row[2],
            "scope": AuditScope(row[3]).value if isinstance(row[3], AuditScope) else row[3],
            "timestamp": row[4],
            "correlation_id": row[5],
            "outcome": row[6],
            "details": json.loads(row[7]) if row[7] else {},
            "event_hash": row[8],
            "prev_event_hash": row[9],
            "hash_alg": row[10] if len(row) > 10 else DEFAULT_HASH_ALG,
            "seq": row[11] if len(row) > 11 else None,
            "link_hash": row[12] if len(row) > 12 else None,
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get audit store statistics.

        Both SELECTs run on ONE pinned snapshot, so the breakdown and the total
        are counts of the same set of rows -- otherwise a concurrent append
        between them yields a breakdown that does not sum to the total.
        """
        def _read(conn):
            breakdown = {}
            for row in conn.execute(
                "SELECT event_type, outcome, COUNT(*) as cnt "
                "FROM audit_events GROUP BY event_type, outcome"
            ).fetchall():
                breakdown[f"{row[0]}:{row[1]}"] = row[2]
            # Breakdown already counted every row on this snapshot;
            # a second COUNT(*) was another full scan per ready probe.
            total = sum(breakdown.values())
            lease = conn.execute(
                "SELECT writer_id, writer_epoch FROM writer_lease WHERE id = 1"
            ).fetchone()
            writer_id = lease[0] if lease else None
            writer_epoch = lease[1] if lease else 0
            return breakdown, total, writer_id, writer_epoch

        breakdown, total, writer_id, writer_epoch = self._read_only(_read)
        anchor_status = self.retention_anchor_status()
        # External-anchor evidence gap: DB contradicts its out-of-DB
        # witness (mismatch/corrupt), the newest floor is unwitnessed
        # (anchor_behind), or history was pruned with no witness at all
        # (unknown + floor > 0). Unknown with nothing pruned is honest
        # unknown in retention_anchor, not a downgrade.
        anchor_gap = (
            anchor_status["status"] in (
                "mismatch", "corrupt", "anchor_behind")
            or (anchor_status["status"] == "unknown"
                and int(anchor_status.get("floor_seq") or 0) > 0))

        return {
            "total_events": total,
            "breakdown": breakdown,
            "db_path": self._db_path,
            "failures": get_audit_failure_count(),
            # Durable alert file (charter decision 2): one fsync'd JSON line
            # per failed audit write, so the failure survives the process.
            # The file may not exist yet (no failure ever recorded).
            "failure_alerts_file": audit_failure_alerts_path(self._db_path),
            # #99 — surfaced so an operator can see whether the writer-identity
            # model is active and how many forced takeovers have occurred.
            "writer_id": writer_id,
            "writer_epoch": writer_epoch,
            "lease_identity_mode": _lease_identity_mode(),
            "writer_fence_total": get_writer_fence_total(),
            # Evidence state for ready: segmented (post-quarantine segment
            # or restored backup, gap explicitly anchored) must not read
            # as plain available/fake-green; unavailable carries the reason.
            "evidence_status": (
                "unavailable" if self._conn is None
                else "evidence_gap" if anchor_gap
                else "segmented" if self._segmented_info
                else "available"),
            # Out-of-DB retention-floor witness verdict (retention_anchor):
            # ok | unknown | anchor_behind | mismatch | corrupt.
            "retention_anchor": anchor_status,
            "quarantine_dir": self._last_quarantine_dir,
            "segment": self._segmented_info,
            "unavailable_reason": self._unavailable_reason,
            # Periodic-backup status for ready (see backup_status interface):
            # last_backup_at / last_backup_seq / ok / last_error /
            # next_attempt_at. A stale or failed backup must be visible
            # here, never hidden behind evidence_status="available".
            "backup": self.backup_status(),
            # Deferred large-DB stats index: ready | building | failed.
            "stats_index": self._stats_index_state,
            "stats_index_error": self._stats_index_error,
        }


# Global audit store instance
_audit_store: Optional[AuditStore] = None
#: 冷会话构造并发化后，多个线程可能同时首次写审计。不加锁会各自构造
#: 一个 AuditStore 并打开同一个 sqlite 库，既浪费连接也可能撞锁。
_audit_store_lock = threading.Lock()
#: AUDIT_DB_PATH 未配置是确定性配置错误：不设负缓存时，每次审计写
#: 都重试构造 + 重报降级，实测拖慢工具注册约 2.6s/次。缓存首次
#: 失败文案，env 仍未配置时立即抛同一错误；一旦配置即清缓存重试，
#: 配置了但库损坏的路径不进负缓存（可自愈重试语义不变）。
_audit_unconfigured_error: Optional[str] = None

# CRIT-1C (PHASE 3.6 / D17): audit write failures must not be silently swallowed.
# Central failure counter -- incremented whenever an audit write to the
# authoritative store raises, so operators can observe "Evidence=missing"
# instead of a green dashboard. This is Layer 1 of the two-layer fix; it makes
# the audit Evidence layer *observable* WITHOUT changing availability semantics
# (LOW tier is still allowed to keep running, but the failure is no longer
# silent). Layer 2 (blocking for critical/sovereignty-sensitive actions) is a
# separate, deliberate decision owned by the human (see H-D17 :163).
_audit_failure_total = 0
_audit_failure_lock = threading.Lock()
_audit_failure_ever = False


def verify_chain_integrity(conn) -> Tuple[bool, int]:
    """Verify the audit hash chain over an ALREADY-OPEN connection.

    This is the read-only entry point for monitoring and CI gates that must
    inspect a store WITHOUT constructing an :class:`AuditStore`. Constructing a
    store is **not** read-only: ``_init_db`` issues DDL and COMMITS it (schema
    creation, additive migrations, ``CREATE UNIQUE INDEX``, anchor seeding),
    which silently mutates the very file we claim to be only inspecting. Against
    a deployed -- or forensically frozen -- audit store that is unacceptable, so
    callers open their own connection (normally ``file:...?mode=ro`` plus
    ``PRAGMA query_only=ON``) and hand it here.

    Returns ``(is_ok, total_events)``; semantics are identical to
    :meth:`AuditStore.verify_integrity` -- including the external
    retention-anchor gate: a DB rolled back / swapped against its
    out-of-DB witness (``mismatch``/``corrupt``) refuses fake-green
    here too, not only on the store path. ``unknown``/``anchor_behind``
    do not fail the chain check (evidence gaps, surfaced in stats).
    In-memory / pathless connections have no anchor file to consult.
    """
    result = AuditStore._verify_integrity_on(conn)
    ok, checked = result
    if not ok:
        return result
    try:
        rows = conn.execute("PRAGMA database_list").fetchall()
    except sqlite3.Error:
        return result
    db_path = next((r[2] for r in rows if r[1] == "main" and r[2]), "")
    if not db_path:
        return result
    floor, floor_hash, _link = AuditStore._retention_state(conn)
    row = conn.execute(
        "SELECT last_seq, last_hash FROM chain_state WHERE id = 1"
    ).fetchone()
    tail_seq = int(row[0]) if row else 0
    tail_hash = row[1] if row else None

    def hash_at_seq(seq: int) -> Optional[str]:
        found = conn.execute(
            "SELECT event_hash FROM audit_events WHERE seq = ?",
            (seq,)).fetchone()
        return found[0] if found else None

    status = _retention_anchor.assess_anchor(
        db_path, floor_seq=floor, floor_hash=floor_hash,
        tail_seq=tail_seq, tail_hash=tail_hash,
        hash_at_seq=hash_at_seq)
    if status["status"] in ("mismatch", "corrupt"):
        logger.warning(
            "audit verify_chain_integrity refused fake-green on %s: "
            "external retention anchor %s: %s",
            db_path, status["status"], status.get("reason"))
        return False, checked
    return result


_AUDIT_FAILURE_ALERT_MAX_BYTES = 1_048_576  # 1MB cap on the alert file (see below).


def audit_failure_alerts_path(db_path: str) -> str:
    """Durable per-database audit-failure alert file (sibling of the DB)."""
    return f"{db_path}.failures.log"


def _truncate_audit_failure_alerts(path: str) -> None:
    """Shrink an over-cap alert file to its newest half (line-aligned)."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            if size <= _AUDIT_FAILURE_ALERT_MAX_BYTES:
                return
            fh.seek(size - _AUDIT_FAILURE_ALERT_MAX_BYTES // 2)
            keep = fh.read(_AUDIT_FAILURE_ALERT_MAX_BYTES // 2)
        nl = keep.find(b"\n")
        keep = keep[nl + 1:] if nl >= 0 else keep
        with open(path, "wb") as fh:
            fh.write(keep)
            fh.flush()
            os.fsync(fh.fileno())
    except Exception as exc:  # noqa: BLE001 - truncating must never raise
        logger.warning("audit failure alert truncate failed (%s): %s", path, exc)


# Bounds on caller-descriptor lists in one alert line: a public batch can
# carry arbitrarily many events, and the alert file is capped at 1MB, so
# an unbounded id list would let one line evict every other caller's line
# at truncate time. Truncation is explicit (``<key>_truncated`` counts
# what was omitted), never silent.
_ALERT_LIST_CAP = 1024
_ALERT_STR_CAP = 256


def _sanitize_alert_caller(caller: Any) -> Dict[str, Any]:
    """Whitelist + redact + bound one caller descriptor for an alert line.

    Only traceability metadata survives: ids, type, scope, outcome, event
    count. Anything else a caller put in the descriptor (above all
    ``details`` payload) is dropped. Principal/correlation strings pass
    through ``redact_text`` (an email-shaped principal or a secret echoed
    into a correlation id must not land in the alert file); ``event_ids``
    are the trace key and are kept verbatim, length-capped.
    """
    if not isinstance(caller, dict):
        caller = {}
    out: Dict[str, Any] = {}
    for key in ("event_ids", "correlation_ids", "principal_ids",
                "event_types", "scopes", "outcomes"):
        raw = caller.get(key) or []
        if not isinstance(raw, (list, tuple)):
            raw = [raw]
        values = []
        for value in raw[:_ALERT_LIST_CAP]:
            text = str(value)[:_ALERT_STR_CAP]
            if key in ("correlation_ids", "principal_ids"):
                text = redact_text(text)
            values.append(text)
        out[key] = values
        if len(raw) > _ALERT_LIST_CAP:
            out[f"{key}_truncated"] = len(raw) - _ALERT_LIST_CAP
    try:
        out["events"] = max(0, int(caller.get("events") or 0))
    except (TypeError, ValueError):
        out["events"] = 0
    return out


def _write_audit_failure_alerts(db_path: str, *, kind: str | None,
                                error: BaseException | None,
                                callers: List[Dict[str, Any]],
                                events: int | None = None) -> None:
    """Append one fsync'd JSON line per failed caller, in ONE write.

    Charter decision 2: an audit write failure must be visible AFTER the
    process dies, not just in process memory. The alert file is the durable
    evidence (the #27-3 loss was discovered only when the hash chain could
    not be re-derived). It is capped at 1MB with tail-truncate: under a
    failure storm an unbounded alert file would itself eat the disk quota
    that caused the failure. If the alert write itself fails (disk full),
    fall back to a stderr warning -- the in-memory counter still counts,
    and the original write exception is never masked by alerting.

    Per-caller lines share one ``batch_id``/``batch_affected_writes``/
    ``batch_events`` and carry ``caller_index``; each line's own
    ``affected_writes`` is 1, so summing that field over the whole file
    still yields the total failed-caller count across both the old
    single-line era (one line, affected_writes=N) and this one (N lines,
    1 each). All lines are joined and written with a single flush+fsync:
    per-caller traceability without one fsync per caller.
    """
    path = audit_failure_alerts_path(db_path)
    ts = time.time()
    batch_id = uuid.uuid4().hex
    error_text = (
        redact_text(f"{type(error).__name__}: {error}")
        if error is not None else None)
    lines = []
    for index, caller in enumerate(callers):
        record = {
            "ts": ts,
            "kind": kind,
            "error": error_text,
            "db_path": db_path,
            "affected_writes": 1,
            "batch_affected_writes": len(callers),
            "batch_id": batch_id,
            "caller_index": index,
            **_sanitize_alert_caller(caller),
        }
        if events is not None:
            record["batch_events"] = events
        lines.append(json.dumps(record, ensure_ascii=False))

    def _append_and_maybe_truncate() -> None:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        if os.path.getsize(path) > _AUDIT_FAILURE_ALERT_MAX_BYTES:
            _truncate_audit_failure_alerts(path)

    try:
        # 追加与截断同锁（append-sweep）：截断是读全量→整份覆盖，
        # 无锁时另一进程在截断读后追加的行会被覆盖丢掉——丢的正是
        # 审计失败证据。拿不到锁（磁盘满到锁文件都建不了 / 超时）
        # 时退回无锁只追加不截断：证据优先于 1MB 上限。
        try:
            with exclusive_file_lock(
                    f"{path}.lock", timeout=5.0,
                    description="审计失败告警"):
                _append_and_maybe_truncate()
        except Exception:  # noqa: BLE001 - fall back to append-only
            with open(path, "a", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
    except Exception as exc:  # noqa: BLE001 - alerting must never raise
        logger.warning("audit failure alert unwritable (%s): %s", path, exc)


def read_audit_failure_alerts(db_path: str, *, limit: int = 100) -> list[dict[str, Any]]:
    """Read the newest audit-failure alerts for a database (bounded tail read).

    Returns [] when the file does not exist (no failure ever recorded) or
    cannot be read. Unparseable lines are returned as {"raw": line} so a
    corrupt alert file still shows its content instead of hiding it.
    """
    path = audit_failure_alerts_path(db_path)
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - 4 * 1024 * 1024))
            lines = fh.read(4 * 1024 * 1024).decode(
                "utf-8", errors="replace").splitlines()
    except (FileNotFoundError, OSError):
        return []
    out: list[dict[str, Any]] = []
    judged_limit = _cv.judged_count(limit)
    tail = int(judged_limit) if judged_limit is not None else 100
    for line in lines[-tail:] if tail else []:
        try:
            out.append(json.loads(line))
        except ValueError:
            out.append({"raw": line})
    return out


def record_audit_failure(db_path: str | None = None, *, kind: str | None = None,
                         error: BaseException | None = None,
                         affected_writes: int = 1,
                         events: int | None = None,
                         callers: List[Dict[str, Any]] | None = None) -> None:
    """Increment the global audit-failure counter (CRIT-1C / D17 LOW tier signal).

    With ``db_path`` given, also append durable JSON alert lines to
    ``<db_path>.failures.log`` so the failure survives the process
    (in-memory-only was the gap: the counter died with the process and the
    #27-3 event loss left no trace at all). Callers without a database
    context (policy kernel) keep the old in-memory-only behaviour.

    One alert line per failed caller: pass ``callers`` (one descriptor
    per caller request that failed together -- see
    ``AuditStore._alert_caller``) and the counter advances by
    ``len(callers)``, matching the per-caller write-health ``failed``
    count, with each line traceable to that caller's event(s). Without
    descriptors, ``affected_writes`` caller lines with empty metadata
    are written (legacy call sites pass the default 1 and are unchanged).
    Alerting never raises: a failed alert write is logged, the counter
    still counts, and the caller's original exception propagates.
    """
    global _audit_failure_total, _audit_failure_ever
    # counter_value sole judgement: garbage affected_writes/callers
    # never raise (documented never-raises), bare strings never
    # char-split, batch allocation capped.
    descriptors = _cv.failure_descriptors(callers, affected_writes)
    with _audit_failure_lock:
        _audit_failure_total = _cv.total_or_zero(_audit_failure_total) \
            + len(descriptors)
        _audit_failure_ever = True
    if db_path:
        _write_audit_failure_alerts(
            db_path, kind=kind, error=error,
            callers=descriptors, events=events)


def get_audit_failure_count() -> int:
    """Return the number of audit writes that failed since process start."""
    return _cv.total_or_zero(_audit_failure_total)


def audit_failure_occurred() -> bool:
    """True once any audit write has failed this process (monotonic)."""
    return _audit_failure_ever


# --- write-health watermarks -------------------------------------------------
# Why this exists (and why it is NOT "time since the last event"):
# an idle system has no audit traffic at all, so "time since MAX(timestamp)"
# grows forever and says nothing about write health. The honest question is
# "is a write request that some caller already issued still not committed?".
# Every public event append therefore brackets itself with begin/end here:
#
#   * ``inflight``      -> writes issued but not yet committed (the real backlog)
#   * ``failure_streak``-> a write failed and no later write has succeeded
#
# That yields: idle -> 0; blocked/stalled writer -> oldest in-flight age;
# failing writer -> failing signal. It is process-local by design: audit writes
# are synchronous in the writing process, so this is the health of THIS
# process's write path. If the whole process dies, its own metrics die with
# it and the service-heartbeat rule is the honest detector.
#
# Cost is one uncontended lock + a dict insert/remove per append (or per batch,
# not per event), which is noise next to the SQLite transaction itself.
@dataclass
class _WriteHealthState:
    lock: threading.Lock = field(default_factory=threading.Lock)
    # token -> start timestamp of each append request not yet finished.
    inflight: Dict[int, float] = field(default_factory=dict)
    next_token: int = 0
    attempted: int = 0
    succeeded: int = 0
    failed: int = 0
    last_attempt_ts: Optional[float] = None
    last_success_ts: Optional[float] = None
    last_failure_ts: Optional[float] = None
    # Consecutive failed appends since the last success. Non-zero == "failing":
    # we have positive proof of a failed write and no proof of recovery yet.
    failure_streak: int = 0
    last_failure_kind: Optional[str] = None


_write_health_state = _WriteHealthState()


def _begin_audit_write() -> int:
    """Mark one event-append request as in-flight. Never raises."""
    try:
        state = _write_health_state
        now = time.time()
        with state.lock:
            token = state.next_token
            state.next_token += 1
            state.inflight[token] = now
            state.attempted += 1
            state.last_attempt_ts = now
            return token
    except Exception:  # noqa: BLE001 - observability must not fail writes
        return -1


def _end_audit_write(token: int, ok: bool, error: Optional[BaseException] = None) -> None:
    """Mark one event-append request as finished. Never raises."""
    if token < 0:
        return
    try:
        state = _write_health_state
        now = time.time()
        with state.lock:
            state.inflight.pop(token, None)
            if ok:
                state.succeeded += 1
                state.last_success_ts = now
                state.failure_streak = 0
                state.last_failure_kind = None
            else:
                state.failed += 1
                state.last_failure_ts = now
                state.failure_streak += 1
                state.last_failure_kind = _classify_write_error(error)
    except Exception:  # noqa: BLE001 - observability must not fail writes
        pass


def _classify_write_error(error: Optional[BaseException]) -> str:
    """Name the failure mode so an operator can tell disk from lock from fence."""
    if isinstance(error, AuditDiskFullError):
        return "disk_full"
    if isinstance(error, AuditCorruptionError):
        return "corruption"
    if isinstance(error, AuditUnavailableError):
        return "unavailable"
    if isinstance(error, AuditIOError):
        return "io_error"
    code = _primary_sqlite_code(error)
    if code in (_SQLITE_BUSY, _SQLITE_LOCKED, _SQLITE_READONLY):
        return "db_locked"
    if code == _SQLITE_IOERR:
        return "io_error"
    if code in _CORRUPTION_SQLITE_CODES:
        return "corruption"
    return type(error).__name__ if error is not None else "unknown"


def get_audit_write_health(now: Optional[float] = None) -> Dict[str, Any]:
    """Read-only snapshot of the audit write path's health watermarks.

    ``now`` exists so diagnostics/tests can evaluate ages against a chosen
    instant; production callers omit it and get real wall-clock ages.

    Keys:
      inflight / oldest_inflight_age_seconds -- issued-but-uncommitted backlog
      failing / failure_streak / last_failure_kind -- unproven-recovery failures
      attempted / succeeded / failed -- cumulative outcomes since process start
      last_attempt_ts / last_success_ts / last_failure_ts -- raw watermarks
    """
    state = _write_health_state
    now_ts = (
        time.time()
        if now is None
        or not isinstance(now, (int, float))
        or isinstance(now, bool)
        or now != now
        or abs(now) == float('inf')
        else float(now)
    )
    with state.lock:
        oldest = min(state.inflight.values()) if state.inflight else None
        return {
            "inflight": len(state.inflight),
            "oldest_inflight_started_ts": oldest,
            "oldest_inflight_age_seconds": (
                max(0.0, now_ts - oldest) if oldest is not None else 0.0
            ),
            "attempted": state.attempted,
            "succeeded": state.succeeded,
            "failed": state.failed,
            "last_attempt_ts": state.last_attempt_ts,
            "last_success_ts": state.last_success_ts,
            "last_failure_ts": state.last_failure_ts,
            "failure_streak": state.failure_streak,
            "failing": state.failure_streak > 0,
            "last_failure_kind": state.last_failure_kind,
        }


# A-01: append-lock hold duration -- a root-cause signal for R-G2-07c (a backfill
# can hold the append lock for minutes) and U50 (full-chain verify_integrity holds
# it ~264 s at 1e7 rows). One "last hold" gauge + one cumulative counter answers
# "is the lock stuck, and who is holding it" without a histogram.
audit_lock_hold_seconds_last = gauge(
    "audit_lock_hold_seconds_last",
    "Duration the AuditStore append lock was last held (seconds).",
    "seconds",
)
audit_lock_hold_seconds_total = counter(
    "audit_lock_hold_seconds_total",
    "Cumulative time the AuditStore append lock has been held (seconds).",
    "seconds",
)


def _record_lock_hold(duration: float, name: str) -> None:
    """Record an append-lock hold and warn if it was unusually long.

    Wrapped in try/except because a metric must never break the write path.
    """
    try:
        audit_lock_hold_seconds_last.set(duration)
        audit_lock_hold_seconds_total.inc(duration)
        if duration > 1.0:
            logger.warning(
                "audit append-lock held %.3fs in %s", duration, name)
    except Exception:  # noqa: BLE001 - observability must not fail writes
        pass


def get_audit_store() -> AuditStore:
    """Get or create the global audit store instance.

    构造/打开失败时先写一条 ``evt=db.open.failed subsystem=audit``（带相对
    数据目录的路径与 sqlite 原文），再原样抛出——调用方据此决定降级，而日志
    不会丢失"是哪个库、为什么"。
    """
    global _audit_store, _audit_unconfigured_error
    if _audit_store is None and _audit_unconfigured_error is not None:
        # ci732626: configuration can also arrive via
        # JARVIS_DATA_DIR (AuditStore falls back to
        # <data root>/audit_store.db); the negative cache must
        # clear when either declaration appears, and must not
        # be entered when a data root was configured but the
        # open failed for another reason.
        if not (os.environ.get("AUDIT_DB_PATH") or "").strip() \
                and not default_data_file("audit_store.db"):
            raise RuntimeError(_audit_unconfigured_error)
        _audit_unconfigured_error = None
    if _audit_store is not None:
        # The singleton follows AUDIT_DB_PATH: if the declaration moved
        # since it was bound (a background thread bound it during a
        # transient-path window), rebind in place before handing it out.
        # A manually installed explicit store (_follow_env False) is
        # returned untouched.
        _audit_store._rebind_to_env_if_changed()
        return _audit_store
    with _audit_store_lock:
        if _audit_store is None:
            try:
                store = AuditStore()
                store._follow_env = True
                store.initialize()  # 存在即 READY：构造完成即视为就绪
            except Exception as exc:
                try:
                    from ...observability import boot_report

                    boot_report.record_db_open_failure(
                        "audit",
                        os.environ.get("AUDIT_DB_PATH") or "<AUDIT_DB_PATH 未配置>",
                        exc,
                        action=(
                            "degraded: 审计链停止写入检查点；修复数据目录写权限、"
                            "隔离/重建损坏库或配置 AUDIT_DB_PATH 后重启"
                        ),
                    )
                except Exception:  # noqa: BLE001 - 日志失败不能掩盖原始异常
                    pass
                if not (os.environ.get("AUDIT_DB_PATH") or "").strip() \
                        and not default_data_file("audit_store.db"):
                    _audit_unconfigured_error = str(exc)
                raise
            _audit_store = store
    # Covers a declaration that moved while construction was in flight,
    # and the losing side of a concurrent first creation.
    _audit_store._rebind_to_env_if_changed()
    return _audit_store


def get_audit_connection() -> "sqlite3.Connection":
    """Expose the audit store's SQLite connection.

    Used by the agent-safety execution fence (``src/kernels/execution/fence.py``)
    so the fence check and the audit append share ONE connection/transaction and
    are therefore atomic. The fence tables live in the same database file.
    """
    conn, _lock = get_audit_connection_and_lock()
    return conn


def get_audit_connection_and_lock():
    """The audit connection TOGETHER WITH the lock that serializes it.

    Sharing the connection without sharing this lock is a data race: audit
    appends hold it across BEGIN IMMEDIATE..commit, and a second user of the
    same handle (the executor fence) otherwise executescript()s over the
    writer's in-flight transaction (implicitly committing it), refuses its
    own acquire with "cannot start a transaction within a transaction", or
    hits sqlite3 SystemError on simultaneous use. Any borrower of the
    connection must hold this lock for every statement on it.
    """
    store = get_audit_store()
    store._ensure_connection()
    return store._conn, store._lock


def log_event(
    event_type: AuditEventType,
    principal_id: str,
    scope: AuditScope,
    outcome: str,
    details: Optional[Dict[str, Any]] = None,
    correlation_id: Optional[str] = None,
) -> AuditEvent:
    """Log an audit event."""
    return get_audit_store().log_event(event_type, principal_id, scope, outcome, details, correlation_id)


def verify_audit_integrity() -> Tuple[bool, int]:
    """Verify audit log integrity."""
    return get_audit_store().verify_integrity()


def audit_query(
    principal_id: Optional[str] = None,
    scope: Optional[AuditScope] = None,
    start_time: Optional[float] = None,
    end_time: Optional[float] = None,
    outcome: Optional[str] = None,
    event_type: Optional[AuditEventType] = None,
    correlation_id: Optional[str] = None,
    limit: Optional[int] = None,
    reverse: bool = False,
    details_action: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Query audit events."""
    return get_audit_store().query_events(
        principal_id=principal_id,
        scope=scope,
        start_time=start_time,
        end_time=end_time,
        outcome=outcome,
        event_type=event_type,
        correlation_id=correlation_id,
        limit=limit,
        reverse=reverse,
        details_action=details_action,
    )


def audit_count(
    principal_id: Optional[str] = None,
    scope: Optional[AuditScope] = None,
    start_time: Optional[float] = None,
    end_time: Optional[float] = None,
    outcome: Optional[str] = None,
    event_type: Optional[AuditEventType] = None,
    correlation_id: Optional[str] = None,
    details_action: Optional[str] = None,
) -> int:
    """Count audit events matching the same filters as ``audit_query``."""
    return get_audit_store().count_events(
        principal_id=principal_id,
        scope=scope,
        start_time=start_time,
        end_time=end_time,
        outcome=outcome,
        event_type=event_type,
        correlation_id=correlation_id,
        details_action=details_action,
    )


def audit_get_event(event_id: str) -> Optional[Dict[str, Any]]:
    """Get a single audit event."""
    return get_audit_store().get_event(event_id)


def audit_stats() -> Dict[str, Any]:
    """Get audit store statistics."""
    return get_audit_store().get_stats()


def audit_verification_coverage() -> Dict[str, Any]:
    """Audit hash-chain verification coverage (C2).

    Surfaced via the /v1/ready health endpoint so that "the chain has not been
    re-derived in N days" or "the history is only partially covered by
    checkpoints" cannot hide behind a green dashboard. Returns the dict produced
    by AuditStore.verification_coverage(): tail_seq, covered_through,
    uncovered_events, coverage_ratio, checkpoint_count, oldest_verified_at,
    newest_verified_at, rooted_at_genesis. Read-only: opens a snapshot
    connection and re-derives checkpoints from raw events.
    """
    return get_audit_store().verification_coverage()


def audit_failure_count() -> int:
    """Return the number of audit writes that failed since process start.

    CRIT-1C / D17 (Layer 1): this is the observable "Evidence=missing" signal.
    It is monotonically increasing for the life of the process and is surfaced
    via audit_stats() and the /v1/ready health endpoint.
    """
    return get_audit_failure_count()
