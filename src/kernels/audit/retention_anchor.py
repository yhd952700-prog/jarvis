"""Retention-floor external anchor: an out-of-DB witness for the pruned prefix.

WHY
---
``retention_state.pruned_through_*`` and ``chain_state`` live INSIDE the audit
DB. Quarantine, replace, or roll back the DB file and the floor anchor travels
with it: a swapped-in older chain (or a fresh genesis) verifies against its
own in-DB floor and reads fake-green. ``verification_checkpoints`` are likewise
in-DB derived data, the backup sidecar is observability-only (explicitly not
trusted for recovery), and ``external_anchor.py`` / ``transparency_anchor.py``
ship verification math with no transport wired into the store. None of them
witness the retention floor from outside the DB file set.

WHAT THIS IS
------------
A minimal append-only JSONL file BESIDE the DB (``<db>.retention-anchor.jsonl``,
same data directory). Quarantine moves only the DB file set (db/-wal/-shm/
-journal), so the anchor stays behind as a witness. On every retention prune,
verification checkpoint, and segment anchoring, the store appends one record::

    {kind, pruned_through_seq, pruned_through_hash,
     pruned_through_link_hash, tail_seq, tail_hash, ts}

The append is a single ``O_APPEND`` write + ``fsync`` (file and directory), so
a crash leaves either the whole line or a torn final line -- and a torn or
otherwise corrupt line is read FAIL-CLOSED (:class:`AnchorCorruptError`),
never skipped. Records must be monotone in ``pruned_through_seq`` and
``tail_seq``; a regressing record is corruption, not history.

WHAT THIS IS NOT
----------------
Not a signature and not independent custody: anyone who can rewrite the data
directory can rewrite the anchor too. It detects DB rollback/replacement/
quarantine-loss when the anchor file itself is intact -- the same trust level
as the quarantine tombstone, but covering normal pruning. Genuine external
custody still needs a real ``ExternalLogTransport`` (see external_anchor.py).

ASSESSMENT (see :func:`assess_anchor`)
--------------------------------------
* ``unknown``      -- no anchor file / no records: nothing witnessed. Honest
  unknown, never presented as verified. (If the DB floor is > 0 the caller
  downgrades evidence to ``evidence_gap``: pruned history, no witness.)
* ``ok``           -- DB floor/tail are consistent with the latest anchor.
* ``anchor_behind``-- DB floor advanced past the latest anchor (crash between
  prune commit and anchor append, or a failed append): the newest floor is
  unwitnessed. Evidence gap, but not proof of rollback.
* ``mismatch``     -- DB floor/tail regressed below the anchor, or the hash at
  an anchored seq differs: rollback / swapped DB. Refuse fake-green.
* ``corrupt``      -- anchor file unreadable/corrupt: fail closed.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any, Callable, Dict, List, Optional

ANCHOR_SUFFIX = ".retention-anchor.jsonl"

_MAX_ANCHOR_BYTES = 64 * 1024 * 1024
_MAX_ANCHOR_RECORDS = 1_000_000


class AnchorCorruptError(ValueError):
    """The anchor file exists but cannot be trusted (fail-closed read)."""


def anchor_path_for(db_path: str) -> str:
    """Anchor file path: beside the DB, outside the quarantined file set."""
    if not isinstance(db_path, str) or not db_path or "\x00" in db_path:
        raise ValueError("db_path must be a nonempty path string")
    return db_path + ANCHOR_SUFFIX


def _fsync_dir(path: str) -> None:
    # Sole directory-fsync authority: src/common/atomic_write.py.
    from pathlib import Path

    from src.common.atomic_write import fsync_directory

    fsync_directory(Path(path or "."))


def append_anchor(db_path: str, record: Dict[str, Any]) -> Dict[str, Any]:
    """Atomically append one anchor record (single O_APPEND write + fsync).

    Returns the record as written (``ts`` filled in when absent). Raises
    ``OSError`` on failure -- the caller decides how to surface it; the
    record is never silently dropped here.
    """
    from src.common.retention_value import anchor_record_or_none

    cleaned = anchor_record_or_none(record)
    if cleaned is None:
        raise ValueError("invalid retention anchor record")
    record = cleaned
    record.setdefault("ts", time.time())
    line = (json.dumps(record, sort_keys=True, ensure_ascii=False)
            + "\n").encode("utf-8")
    path = anchor_path_for(db_path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        written = os.write(fd, line)
        if written != len(line):
            raise OSError(
                f"short anchor write: {written}/{len(line)} bytes to {path}")
        os.fsync(fd)
    finally:
        os.close(fd)
    _fsync_dir(os.path.dirname(os.path.abspath(path)))
    return record


def _validate_record(obj: Any, lineno: int) -> Dict[str, Any]:
    from src.common.retention_value import anchor_record_or_none

    cleaned = anchor_record_or_none(obj, require_ts=True)
    if cleaned is None:
        # Never echo the offending value: a corrupt witness line may
        # carry a secret field, and the reason rides into status.
        raise AnchorCorruptError(
            f"anchor line {lineno}: invalid anchor record")
    return cleaned


def read_anchors(path: str) -> List[Dict[str, Any]]:
    """Read all anchor records, fail-closed.

    Missing file -> ``[]`` (unknown, caller decides). Any corrupt line,
    invalid field, or non-monotone floor/tail raises
    :class:`AnchorCorruptError` -- a damaged witness is never partially
    believed by skipping the bad line.
    """
    if not isinstance(path, str) or not path or "\x00" in path:
        raise AnchorCorruptError("anchor path invalid")
    # Stream line by line with a per-line cap: readlines() held the
    # whole (<=64MiB) file plus a line list beside the records, and
    # one giant line was read whole before any cap could judge it.
    records: List[Dict[str, Any]] = []
    try:
        if os.path.getsize(path) > _MAX_ANCHOR_BYTES:
            raise AnchorCorruptError("anchor file too large")
        fh = open(path, encoding="utf-8")
    except AnchorCorruptError:
        raise
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise AnchorCorruptError(f"anchor file unreadable: {exc}") from exc
    with fh:
        lineno = 0
        while True:
            line = fh.readline(1024 * 1024 + 1)
            if not line:
                break
            lineno += 1
            if lineno > _MAX_ANCHOR_RECORDS:
                raise AnchorCorruptError(
                    "anchor file has too many records")
            if len(line) > 1024 * 1024 and not line.endswith("\n"):
                raise AnchorCorruptError(
                    f"anchor line {lineno}: line too long")
            if not line.strip():
                raise AnchorCorruptError(f"anchor line {lineno}: blank line")
            try:
                obj = json.loads(line)
            except ValueError as exc:
                raise AnchorCorruptError(
                    f"anchor line {lineno}: invalid JSON: {exc}") from exc
            record = _validate_record(obj, lineno)
            if records:
                prev = records[-1]
                if (record["pruned_through_seq"] < prev["pruned_through_seq"]
                        or record["tail_seq"] < prev["tail_seq"]):
                    raise AnchorCorruptError(
                        f"anchor line {lineno}: floor/tail regressed "
                        f"({prev['pruned_through_seq']}/{prev['tail_seq']} -> "
                        f"{record['pruned_through_seq']}/{record['tail_seq']})")
            records.append(record)
    return records


def assess_anchor(
    db_path: str,
    *,
    floor_seq: int,
    floor_hash: Optional[str],
    tail_seq: int,
    tail_hash: Optional[str],
    hash_at_seq: Optional[Callable[[int], Optional[str]]] = None,
) -> Dict[str, Any]:
    """Compare the live DB floor/tail against the external anchor.

    ``hash_at_seq`` (optional) returns the stored ``event_hash`` for a seq
    still present in the DB, or ``None`` when pruned/absent. It catches a
    swapped DB whose seq counts look plausible but whose history differs at
    an anchored seq. Never raises for anchor problems: they are reported as
    ``corrupt``/``mismatch`` statuses (fail-closed verdicts, not exceptions
    the caller might swallow into a green).
    """
    from src.common.retention_value import hash_text_or_none, seq_or_none

    judged_floor = seq_or_none(floor_seq)
    judged_tail = seq_or_none(tail_seq)
    hashes_ok = all(
        h is None or hash_text_or_none(h) is not None
        for h in (floor_hash, tail_hash))
    try:
        path = anchor_path_for(db_path)
    except ValueError:
        path = ""
    base: Dict[str, Any] = {
        "anchor_file": path,
        "floor_seq": judged_floor,
        "tail_seq": judged_tail,
        "anchor": None,
    }
    if (judged_floor is None or judged_tail is None or not hashes_ok
            or not path or judged_floor > judged_tail):
        return {**base, "status": "corrupt",
                "reason": "live floor/tail shape invalid; "
                          "anchor not assessed"}
    floor_seq, tail_seq = judged_floor, judged_tail
    try:
        records = read_anchors(path)
    except AnchorCorruptError as exc:
        return {**base, "status": "corrupt", "reason": str(exc)}
    if not records:
        return {**base, "status": "unknown",
                "reason": "no external retention anchor recorded"}
    anchor = records[-1]
    base["anchor"] = anchor
    base["anchor_records"] = len(records)

    def mismatch(reason: str) -> Dict[str, Any]:
        return {**base, "status": "mismatch", "reason": reason}

    if floor_seq < anchor["pruned_through_seq"]:
        return mismatch(
            f"retention floor regressed: db floor {floor_seq} < anchored "
            f"pruned_through {anchor['pruned_through_seq']} "
            "(rollback / replaced DB)")
    if tail_seq < anchor["tail_seq"]:
        return mismatch(
            f"chain tail regressed: db tail {tail_seq} < anchored tail "
            f"{anchor['tail_seq']} (rollback / replaced DB)")
    if (floor_seq == anchor["pruned_through_seq"]
            and anchor["pruned_through_hash"] is not None
            and floor_hash != anchor["pruned_through_hash"]):
        return mismatch(
            "retention floor hash differs from anchored pruned_through_hash "
            "(different chain at the same floor)")
    if (tail_seq == anchor["tail_seq"]
            and anchor["tail_hash"] is not None
            and tail_hash != anchor["tail_hash"]):
        return mismatch(
            "chain tail hash differs from anchored tail_hash "
            "(different chain at the same tail)")
    if hash_at_seq is not None:
        # History check at anchored seqs still present in the DB. The floor
        # seq itself is pruned (absent) in the normal case; the anchored
        # tail seq is present unless it too has since been pruned, in which
        # case floor_seq > anchor tail and the floor checks above govern.
        for seq, expected in (
                (anchor["tail_seq"], anchor["tail_hash"]),
                (anchor["pruned_through_seq"],
                 anchor["pruned_through_hash"])):
            if expected is None or seq <= 0:
                continue
            try:
                present = hash_at_seq(seq)
            except Exception:  # noqa: BLE001 - fail closed, no echo
                return {**base, "status": "corrupt",
                        "reason": "hash lookup at anchored seq failed"}
            if present is not None and hash_text_or_none(present) is None:
                return {**base, "status": "corrupt",
                        "reason": "hash at anchored seq has invalid shape"}
            if present is not None and present != expected:
                return mismatch(
                    f"event hash at anchored seq {seq} differs from anchor "
                    "(swapped DB history)")
    if floor_seq > anchor["pruned_through_seq"]:
        return {**base, "status": "anchor_behind",
                "reason": (
                    f"db floor {floor_seq} past latest anchored "
                    f"pruned_through {anchor['pruned_through_seq']}: newest "
                    "prune is not externally witnessed")}
    return {**base, "status": "ok",
            "reason": "db floor/tail consistent with external anchor"}


def append_anchor_guarded(db_path: str, record: Dict[str, Any]) -> str:
    """Read-check-append under the cross-process file lock.

    The bare read-then-append sequence races across processes: A reads
    tail=10, B appends tail=12, A appends tail=11 -- the file then
    violates monotonicity and every later read is corrupt forever.
    Holding ``exclusive_file_lock`` (sole lock authority in
    src/common/atomic_write.py) across read+check+append makes the
    regressing writer see the newer record and skip instead.

    Returns ``"appended"`` / ``"duplicate"`` (identical to last,
    kind aside) / ``"regressing"`` (behind the witnessed floor/tail;
    caller decides how to surface it -- assess_anchor reports the
    mismatch from the existing records).
    """
    from src.common.atomic_write import exclusive_file_lock
    from src.common.retention_value import anchor_record_or_none

    cleaned = anchor_record_or_none(record)
    if cleaned is None:
        raise ValueError("invalid retention anchor record")
    path = anchor_path_for(db_path)
    with exclusive_file_lock(path + ".lock", description="审计保留锚"):
        existing = read_anchors(path)
        if existing:
            last = existing[-1]
            if all(last.get(k) == v for k, v in cleaned.items()
                   if k not in ("kind", "ts")):
                return "duplicate"
            if (cleaned["pruned_through_seq"]
                    < last["pruned_through_seq"]
                    or cleaned["tail_seq"] < last["tail_seq"]):
                return "regressing"
        append_anchor(db_path, cleaned)
        return "appended"
