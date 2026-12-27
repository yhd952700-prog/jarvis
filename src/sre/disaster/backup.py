"""Disaster Recovery module for Phase 6 SRE.

Why restore() verifies instead of trusting the file
---------------------------------------------------
``create_backup`` writes an ``integrity_hash`` next to the payload, and the old
``restore`` read the file, threw the parsed content away and reported
``success=True`` -- so **any** file with that name "restored" successfully:
a bit-rotted one, a hand-truncated one, and one edited by whoever already had
write access to the backup directory. A recovery path that cannot fail is not a
recovery path; it is a backup you discover is empty during the incident.

Restore therefore recomputes the hash from what it actually read and refuses on
a mismatch, and it hands the recovered data back instead of discarding it.

SCOPE BOUNDARY (U33): this is the in-application DR *record-integrity* library
(per-record hash-verified recovery). It is NOT the portable operational backup
archive -- that is ``scripts/ops/backup.py`` (tar + encrypt + upload). The two
are different layers and intentionally coexist; do not wire one in place of the
other, and neither is currently wired to a production caller.
"""

import json
import os
from datetime import datetime, timezone
from dataclasses import dataclass, field
from hmac import compare_digest
from typing import Any, Dict, Optional
from uuid import uuid4


@dataclass
class BackupRecord:
    """A backup record with snapshot data."""
    backup_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: float = field(default_factory=lambda: datetime.now(timezone.utc).timestamp())
    payload: Dict[str, Any] = field(default_factory=dict)
    resource_snapshot: Dict[str, Any] = field(default_factory=dict)
    integrity_hash: str = ""

    def __post_init__(self) -> None:
        from src.common.backup_value import (
            judged_backup_id, judged_json_object, judged_timestamp)

        if judged_backup_id(self.backup_id) is None:
            raise ValueError("backup_id is invalid")
        if judged_timestamp(self.timestamp) is None:
            raise ValueError("timestamp is invalid")
        if judged_json_object(self.payload) is None or \
                judged_json_object(self.resource_snapshot) is None:
            raise ValueError("payload/resource_snapshot must be JSON objects")
        if not isinstance(self.integrity_hash, str) or (
                self.integrity_hash
                and not _is_hex_digest(self.integrity_hash)):
            raise ValueError("integrity_hash is invalid")


def compute_integrity_hash(
    payload: Any, resource_snapshot: Any
) -> str:
    """Authenticate the two halves of a backup with SHA-256.

    One function for both directions on purpose: a writer and a verifier that
    compute this separately eventually disagree, and then every restore fails
    (or, worse, every restore is skipped).
    """
    import hashlib

    from src.common.backup_value import judged_json_object

    if judged_json_object(payload) is None or \
            judged_json_object(resource_snapshot) is None:
        raise ValueError(
            "payload/resource_snapshot must be JSON objects")
    content = json.dumps({
        "payload": payload,
        "resource_snapshot": resource_snapshot,
    }, sort_keys=True, allow_nan=False)
    return hashlib.sha256(content.encode()).hexdigest()[:16]


def _is_hex_digest(value: str) -> bool:
    """True iff ``value`` is a plain ASCII hex string we can compare safely.

    ``hmac.compare_digest`` raises ``TypeError`` when either side is a ``str``
    containing non-ASCII characters. So a backup whose ``integrity_hash`` field
    is a non-ASCII string (a corrupted file, or one someone hand-edited) used to
    make ``restore`` **raise** -- the recovery path crashed instead of refusing.
    A hash we wrote is always ASCII hex, so anything else is, by construction,
    not ours; the caller below turns it into a fail-closed refusal.
    """
    return bool(value) and value.isascii() and all(
        ch in "0123456789abcdefABCDEF" for ch in value
    )


@dataclass
class DisasterBackupManager:

    backup_dir: str = "./backups"

    def __post_init__(self) -> None:
        from src.common.backup_value import judged_backup_path

        judged = judged_backup_path(self.backup_dir)
        if judged is None:
            raise ValueError("backup_dir is invalid")
        self.backup_dir = str(judged)

    def create_backup(self, payload: Dict[str, Any], resource_snapshot: Dict[str, Any]) -> BackupRecord:
        """Create a backup record."""
        from src.common.backup_value import judged_backup_path

        if judged_backup_path(self.backup_dir) is None:
            raise ValueError("backup_dir is invalid")
        record = BackupRecord(
            payload=payload,
            resource_snapshot=resource_snapshot,
            integrity_hash=self._compute_hash(payload, resource_snapshot),
        )

        # Ensure backup directory exists
        os.makedirs(self.backup_dir, exist_ok=True)

        # Write backup to disk
        backup_path = os.path.join(self.backup_dir, f"backup_{record.backup_id}.json")
        with open(backup_path, "w", encoding="utf-8") as f:
            json.dump({
                "backup_id": record.backup_id,
                "timestamp": record.timestamp,
                "payload": record.payload,
                "resource_snapshot": record.resource_snapshot,
                "integrity_hash": record.integrity_hash,
            }, f, indent=2)

        return record

    def _compute_hash(self, payload: Dict[str, Any], resource_snapshot: Dict[str, Any]) -> str:
        """Compute integrity hash for backup (see :func:`compute_integrity_hash`)."""
        return compute_integrity_hash(payload, resource_snapshot)


@dataclass
class RecoveryRecord:
    def __post_init__(self) -> None:
        from src.common.backup_value import (
            judged_backup_id, judged_json_object, judged_timestamp)

        if self.backup_id != "" and \
                judged_backup_id(self.backup_id) is None:
            raise ValueError("backup_id is invalid")
        if judged_timestamp(self.restored_at) is None:
            raise ValueError("restored_at is invalid")
        if not isinstance(self.success, bool):
            raise ValueError("success must be a bool")
        if self.error is not None and not isinstance(self.error, str):
            raise ValueError("error must be text")
        for value in (self.payload, self.resource_snapshot):
            if value is not None and judged_json_object(value) is None:
                raise ValueError("restored data must be JSON objects")

    """A recovery record.

    ``success`` must mean *the data came back and it was the data we wrote*.
    When it is True, ``payload`` / ``resource_snapshot`` hold what was restored;
    when it is False, ``error`` says why and those stay empty -- "restored
    nothing, successfully" is the failure mode this shape exists to prevent.
    """
    recovery_id: str = field(default_factory=lambda: str(uuid4()))
    backup_id: str = ""
    restored_at: float = field(default_factory=lambda: datetime.now(timezone.utc).timestamp())
    success: bool = False
    error: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    resource_snapshot: Optional[Dict[str, Any]] = None


@dataclass
class RecoveryManager:
    """Manages restoration from backups."""

    backup_dir: str = "./backups"

    def __post_init__(self) -> None:
        from src.common.backup_value import judged_backup_path

        judged = judged_backup_path(self.backup_dir)
        if judged is None:
            raise ValueError("backup_dir is invalid")
        self.backup_dir = str(judged)

    def restore(self, backup_id: str) -> RecoveryRecord:
        """Restore from a backup record, verifying it on the way in."""
        from src.common.backup_value import (
            judged_backup_id, judged_backup_path, judged_json_object)

        # Mutated-after-construction garbage fails closed too, and a
        # traversal/container id never becomes a path or rides the error.
        if judged_backup_path(self.backup_dir) is None:
            return RecoveryRecord(
                backup_id="", success=False,
                error="Backup directory is invalid; refusing to restore")
        judged_id = judged_backup_id(backup_id)
        if judged_id is None:
            return RecoveryRecord(
                backup_id="", success=False,
                error="Backup id is invalid; refusing to restore")
        backup_id = judged_id
        backup_path = os.path.join(self.backup_dir, f"backup_{backup_id}.json")

        if not os.path.exists(backup_path):
            return RecoveryRecord(
                backup_id=backup_id,
                success=False,
                error=f"Backup file not found: {backup_path}",
            )

        try:
            with open(backup_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            return RecoveryRecord(
                backup_id=backup_id,
                success=False,
                error=f"Backup file unreadable ({type(e).__name__}): {e}",
            )

        if not isinstance(data, dict):
            return RecoveryRecord(
                backup_id=backup_id,
                success=False,
                error=(
                    "Backup file is not a JSON object "
                    f"(got {type(data).__name__}); refusing to guess what it was"
                ),
            )

        payload = data.get("payload")
        snapshot = data.get("resource_snapshot")
        raw_declared = data.get("integrity_hash")
        declared = raw_declared if isinstance(raw_declared, str) else ""
        if judged_json_object(payload) is None or \
                judged_json_object(snapshot) is None:
            return RecoveryRecord(
                backup_id=backup_id,
                success=False,
                error=(
                    "Backup payload/resource_snapshot is not a JSON "
                    "object; refusing to report an empty restore "
                    "as success"
                ),
            )
        expected = compute_integrity_hash(payload, snapshot)

        if not declared:
            return RecoveryRecord(
                backup_id=backup_id,
                success=False,
                error=(
                    "Backup carries no integrity hash, so it cannot be shown to "
                    "be the data that was written; refusing to restore it"
                ),
            )
        if not _is_hex_digest(declared):
            # Fail closed on a structurally invalid hash instead of letting
            # compare_digest raise (e.g. a non-ASCII str): a field that is not
            # a hex digest is not a hash this system wrote, so the backup is
            # corrupt or was edited.
            return RecoveryRecord(
                backup_id=backup_id,
                success=False,
                error=(
                    "Backup declares a malformed integrity hash; "
                    "it is not a hash this system wrote, so the file is corrupt "
                    "or was edited. Refusing to restore it; find an earlier "
                    "backup and treat this as an incident."
                ),
            )
        if not compare_digest(declared, expected):
            return RecoveryRecord(
                backup_id=backup_id,
                success=False,
                error=(
                    "Backup failed integrity verification (hash mismatch) -- it "
                    "was modified after it was written. Refusing to restore it; "
                    "find an earlier backup and treat this as an incident."
                ),
            )

        return RecoveryRecord(
            backup_id=backup_id,
            success=True,
            restored_at=datetime.now(timezone.utc).timestamp(),
            payload=payload,
            resource_snapshot=snapshot,
        )
