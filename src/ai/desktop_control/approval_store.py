"""Cross-process persistent approval-binding registry (compres-A).

The approval fingerprint binding used to live only in the service
process memory: a restart lost every pending binding (fail-closed,
but an owner-approved, unexpired action could never continue) and
also lost the consumed set.  This store persists bindings in the
data directory so that:

* an unexpired, owner-approved action can continue after a restart
  (same Space, same Bot, exact kind+params fingerprint);
* a consumed approval can never replay, in any process;
* two processes racing to consume the same approval_id get exactly
  one winner (OS file lock around check-and-mark via the sole
  lock/atomic-write authority src/common/atomic_write.py --
  exclusive_file_lock + atomic_write_bytes, no second copy here).

File: <root>/run/desktop_approval_bindings.json, mode 0600, written
atomically by that authority.
A corrupt / unreadable / wrong-shaped file fails CLOSED: every
operation raises ApprovalBindingError and the file is never silently
reset (resetting would erase consumed records).  Expired bindings
(pending or consumed) are pruned on each write; after expiry the
workflow approval record itself is expired too, so pruning cannot
re-open a replay window.
"""
from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Optional

from src.common.approval_value import (
    approval_id_or_none, binding_record_or_none, epoch_or_none)
from src.common.atomic_write import atomic_write_bytes, exclusive_file_lock, read_bounded_bytes

BINDINGS_FILENAME = "desktop_approval_bindings.json"
_LOCK_FILENAME = "desktop_approval_bindings.lock"
_FORMAT_VERSION = 1
_LOCK_TIMEOUT_SECONDS = 5.0


class ApprovalBindingError(RuntimeError):
    """Binding store refusal; ``reason`` is machine-readable."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"approval binding: {reason} {detail}".strip())
        self.reason = reason


class ApprovalBindingStore:
    def __init__(self, root: Any) -> None:
        if not isinstance(root, (str, Path)) or not str(root).strip():
            raise ApprovalBindingError(
                "approval_binding_store_unavailable", "root must be a path")
        self._dir = Path(root).expanduser() / "run"
        self._path = self._dir / BINDINGS_FILENAME
        self._lock_path = self._dir / _LOCK_FILENAME

    @property
    def path(self) -> Path:
        return self._path

    # -- locking ------------------------------------------------------
    @contextmanager
    def _locked(self):
        try:
            with exclusive_file_lock(
                    self._lock_path, timeout=_LOCK_TIMEOUT_SECONDS,
                    description="审批绑定"):
                try:
                    os.chmod(self._lock_path, 0o600)
                except OSError:
                    pass
                yield
        except TimeoutError as exc:
            raise ApprovalBindingError(
                "approval_binding_store_busy",
                "another process holds the binding lock") from exc
        except OSError as exc:
            raise ApprovalBindingError(
                "approval_binding_store_unavailable", str(exc)) from exc

    # -- load / save (call only under _locked) -------------------------
    def _load_locked(self, now: float, keep_id: str = ""):
        """Return (data, pruned_count).  Corrupt -> fail closed."""
        if not self._path.exists():
            return {"version": _FORMAT_VERSION, "bindings": {}}, 0
        try:
            raw = read_bounded_bytes(self._path)
            data = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            raise ApprovalBindingError(
                "approval_binding_store_corrupt", str(exc)) from exc
        if not isinstance(data, dict) \
                or type(data.get("version")) is not int \
                or data.get("version") != _FORMAT_VERSION \
                or not isinstance(data.get("bindings"), dict):
            raise ApprovalBindingError(
                "approval_binding_store_corrupt", "unexpected shape")
        pruned = 0
        for aid, rec in list(data["bindings"].items()):
            cleaned = binding_record_or_none(rec)
            if approval_id_or_none(aid) is None or cleaned is None:
                raise ApprovalBindingError(
                    "approval_binding_store_corrupt",
                    f"bad record for {aid!r}")
            data["bindings"][aid] = rec = cleaned
            from src.common.expiry import epoch_expired

            if aid != keep_id and epoch_expired(
                    rec.get("expires_at"), now=now):
                del data["bindings"][aid]
                pruned += 1
        return data, pruned

    def _save_locked(self, data: Dict[str, Any]) -> None:
        payload = json.dumps(data, ensure_ascii=False,
                             sort_keys=True).encode("utf-8")
        try:
            atomic_write_bytes(self._path, payload)
            try:
                os.chmod(self._path, 0o600)
            except OSError:
                pass
        except OSError as exc:
            raise ApprovalBindingError(
                "approval_binding_store_unavailable", str(exc)) from exc

    # -- public API -----------------------------------------------------
    @staticmethod
    def _warm_expiry_core(now: float) -> None:
        """锁外预热 expiry 判定核心。

        _load_locked/consume 在跨进程文件锁内调 TS 判定；冷启动
        sidecar 可超过锁超时（5s），持锁者未判完、等锁者先 busy，
        双进程消费恰好一次被冷启动打穿。锁外先判一次（结果不
        用，锁内权威复判不变），锁内只剩热 IPC。"""
        from src.common.expiry import epoch_expired

        epoch_expired(now + 3600.0, now=now)

    @staticmethod
    def _judged_now(now: Optional[float]) -> float:
        judged = epoch_or_none(time.time() if now is None else now)
        if judged is None:
            raise ApprovalBindingError(
                "approval_binding_invalid", "now must be a sane epoch")
        return judged

    def put(self, approval_id: str, record: Dict[str, Any],
            *, now: Optional[float] = None) -> None:
        aid = approval_id_or_none(approval_id)
        cleaned = binding_record_or_none(record)
        if aid is None or cleaned is None:
            raise ApprovalBindingError(
                "approval_binding_invalid", "bad approval id or record")
        now = self._judged_now(now)
        self._warm_expiry_core(now)
        with self._locked():
            data, _ = self._load_locked(now)
            if aid in data["bindings"]:
                raise ApprovalBindingError(
                    "approval_binding_duplicate", aid)
            data["bindings"][aid] = cleaned
            self._save_locked(data)

    def get(self, approval_id: str,
            *, now: Optional[float] = None) -> Optional[Dict[str, Any]]:
        aid = approval_id_or_none(approval_id)
        if aid is None:
            return None
        now = self._judged_now(now)
        self._warm_expiry_core(now)
        with self._locked():
            data, pruned = self._load_locked(now, keep_id=aid)
            if pruned:
                self._save_locked(data)
            rec = data["bindings"].get(aid)
            return dict(rec) if isinstance(rec, dict) else None

    def consume(self, approval_id: str, *, kind: str, fingerprint: str,
                space_id: str, bot_key: str,
                now: Optional[float] = None) -> Dict[str, Any]:  # noqa: C901
        """Atomically check-and-mark consumed under the OS lock.

        Exactly one caller (thread or process) wins; everyone else
        gets approval_already_consumed.  All binding fields are
        re-checked inside the lock, so a verify done before the lock
        can never be raced into a double-spend.
        """
        aid = approval_id_or_none(approval_id)
        if aid is None:
            raise ApprovalBindingError("approval_binding_missing", "bad id")
        now = self._judged_now(now)
        self._warm_expiry_core(now)
        with self._locked():
            data, _ = self._load_locked(now, keep_id=aid)
            rec = data["bindings"].get(aid)
            if rec is None:
                raise ApprovalBindingError(
                    "approval_binding_missing", aid)
            if rec.get("consumed") is True:
                raise ApprovalBindingError(
                    "approval_already_consumed", aid)
            from src.common.expiry import epoch_expired

            if epoch_expired(rec.get("expires_at"), now=now):
                raise ApprovalBindingError(
                    "approval_expired", aid)
            if not isinstance(space_id, str) \
                    or rec.get("space_id", "") != space_id.strip():
                raise ApprovalBindingError(
                    "approval_cross_space", aid)
            if not isinstance(bot_key, str) \
                    or rec.get("bot_key", "") != bot_key.strip():
                raise ApprovalBindingError(
                    "approval_cross_bot", aid)
            if not isinstance(kind, str) or not isinstance(fingerprint, str) \
                    or rec.get("kind") != kind.strip() \
                    or rec.get("fingerprint") != fingerprint.strip():
                raise ApprovalBindingError(
                    "approval_action_mismatch", aid)
            rec["consumed"] = True
            rec["consumed_at"] = now
            self._save_locked(data)
            return dict(rec)

    def cleanup_expired(self, *, now: Optional[float] = None) -> int:
        now = self._judged_now(now)
        self._warm_expiry_core(now)
        with self._locked():
            data, pruned = self._load_locked(now)
            if pruned:
                self._save_locked(data)
            return pruned


__all__ = ["ApprovalBindingError", "ApprovalBindingStore",
           "BINDINGS_FILENAME"]
