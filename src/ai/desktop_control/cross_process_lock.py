"""Cross-process desktop lock (S3-4 ruling on S3-2 real-machine item 1).

The S3-2 DesktopController serial lock is a threading.Lock: it only
serialises tasks inside ONE gateway process. Two gateway processes on
the same machine (double launch, tray + CLI) could each hold their own
in-process lock and drive the shared desktop concurrently.

This module lands the cross-process ruling reusing the established
InstanceLock pattern (src/common/instance_lock.py, also used by D1
startup migration with an independent lock name):

* Lock files live in the data directory: <data>/run/desktop_control.lock
  (the OS mutex) + desktop_control.json (holder metadata, hint only --
  every decision is made by the OS lock itself, never by the file).
* Exactly one process can hold it: a second acquirer gets
  LockBusyError immediately (non-blocking), never a queue.
* Stale-lock identification & reclaim (written rule):
  The mutex is an OS file lock (POSIX flock / Windows msvcrt), so the
  kernel releases it the moment the holder process dies -- there is no
  such thing as a zombie OS lock. What CAN go stale is the metadata
  json (pid/task/actor of a dead holder). A lock is judged STALE iff
  (a) metadata exists naming a pid, (b) that pid is not alive, and
  (c) the OS lock itself can be acquired right now. Reclaim = acquire
  the OS lock and overwrite the metadata with the new holder; the old
  metadata is returned to the caller for audit. If the named pid is
  alive OR the OS lock is contended, it is NOT stale: LockBusyError.
  Metadata with an unverifiable pid (different host / permission) is
  treated by rule (c) alone: acquirable means free, contended means busy.
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

from ...common.instance_lock import (
    InstanceGuardUnavailable,
    InstanceLock,
    InstanceLockBusy,
    instance_root,
)
from ...common.lock_value import holder_or_empty, pid_or_none, single_line_or_none
from ...common.mutex_value import mutex_root_or_none
from .models import LockBusyError

LOCK_NAME = "desktop_control"


def is_pid_alive(pid: Any) -> Optional[bool]:
    """True/False when decidable on this host, None when unverifiable."""
    pid = pid_or_none(pid)
    if pid is None:
        return None
    if pid == os.getpid():
        return True
    # nosemgrep: jarvis-swallow-exception-return-success
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # 结辩：PermissionError 证明进程存在（属其他用户），True 是
        # 「存活」的事实判定，不是谎报成功（与 common/pid_probe 同口径）。
        return True  # exists, owned by someone else
    except OSError:
        return None
    return True


def default_lock_root() -> Path:
    """Data directory the lock lives under (same resolution as InstanceLock)."""
    return instance_root(Path.cwd())


class DesktopCrossProcessLock:
    """One-desktop-driver mutex across processes, backed by InstanceLock."""

    def __init__(self, root: Optional[Any] = None, *, name: str = LOCK_NAME) -> None:
        if root is None:
            base = default_lock_root()
        else:
            judged_root = mutex_root_or_none(root)
            if judged_root is None:
                raise ValueError("invalid desktop lock root")
            base = judged_root
        self._lock = InstanceLock(base, subdir="run", name=name)
        self._holder_info: Dict[str, Any] = {}
        self._depth = 0

    @property
    def held(self) -> bool:
        return self._lock.held

    @property
    def lock_path(self) -> str:
        return str(self._lock._lock_path)

    def read_holder(self) -> Dict[str, Any]:
        return self._lock.read_holder()

    def probe_holder(self) -> Optional[Dict[str, Any]]:
        """Holder info if the desktop is currently driven elsewhere, else None."""
        return self._lock.probe()

    def is_stale(self, holder: Optional[Dict[str, Any]] = None) -> bool:
        """Stale iff metadata names a dead pid AND the OS lock is free.

        Probing briefly acquires/releases a free lock; a contended lock
        proves a live holder regardless of what metadata claims.
        """
        holder = self.read_holder() if holder is None else holder_or_empty(holder)
        if not holder:
            return False
        alive = is_pid_alive(holder.get("pid"))
        if alive is not False:
            return False
        return self._lock.probe() is None

    def acquire(self, task_id: str, *, actor: str = "") -> Dict[str, Any]:
        """Non-blocking acquire; second driver -> LockBusyError.

        Returns reclaim info: {"reclaimed_stale": holder|None} so the
        caller can audit a stale-lock takeover.
        """
        judged_task = single_line_or_none(task_id, 256)
        judged_actor = "" if actor == "" else single_line_or_none(actor, 256)
        if judged_task is None or judged_actor is None:
            raise ValueError("invalid desktop lock task/actor")
        if self._lock.held:
            # Same-instance reentry is refcounted: an inner acquire/exit
            # must never release the outer holder's OS mutex. A tampered
            # depth is garbage, never a crash or a stranded lock.
            depth = self._depth if type(self._depth) is int and 1 <= self._depth <= 1000 else 1
            self._depth = depth + 1
            return {"reclaimed_stale": None, "holder": holder_or_empty(self._holder_info)}
        previous = self.read_holder()
        try:
            self._lock.acquire()
        except InstanceLockBusy as exc:
            holder = exc.holder or self.read_holder()
            raise LockBusyError(
                f"desktop cross-process lock held by {holder!r}; "
                f"task {judged_task!r} refused (only one gateway process may drive the desktop)"
            ) from exc
        except InstanceGuardUnavailable as exc:
            # Fail-closed: a lock we cannot even create must not degrade
            # into "no lock" -- refuse to drive.
            raise LockBusyError(f"desktop cross-process lock unavailable: {exc}") from exc
        reclaimed: Optional[Dict[str, Any]] = None
        if previous and is_pid_alive(previous.get("pid")) is False:
            reclaimed = dict(previous)
        info = {
            "pid": os.getpid(),
            "task_id": judged_task,
            "actor": judged_actor,
            "started_at": time.time(),
        }
        self._holder_info = info
        self._depth = 1
        self._lock.publish(**info)
        return {"reclaimed_stale": reclaimed, "holder": dict(info)}

    def release(self) -> None:
        if not self._lock.held:
            # Not held by this instance: releasing must not clear another
            # holder's metadata or touch its OS mutex.
            self._depth = 0
            return
        depth = self._depth if type(self._depth) is int and 1 <= self._depth <= 1000 else 1
        self._depth = depth - 1
        if self._depth > 0:
            return
        self._lock.clear_metadata()
        self._lock.release()
        self._holder_info = {}

    def __enter__(self) -> "DesktopCrossProcessLock":
        self.acquire(holder_or_empty(self._holder_info).get("task_id") or "task")
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()


__all__ = ["DesktopCrossProcessLock", "LOCK_NAME", "default_lock_root", "is_pid_alive"]
