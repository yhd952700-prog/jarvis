"""lock-check d guards (2026-12-27): residual lock shapes.

Probe-proven (temp dirs only): evil str/dict subclasses crash lock
judging and echo secrets; InstanceLock follows a planted lock-file
symlink (locks/writes the victim) and a planted publish-tmp symlink
(overwrites the victim); holder metadata reads unbounded with
duplicate keys last-wins and a 2MB pad riding out; desktop lock
tampered depth crashes acquire; DistributedLock accepts unbounded
retry/node lists and crashes echoing a tampered lease view.
"""
from __future__ import annotations

import math
import os

import pytest


class EvilStr(str):
    def split(self, *a, **k):  # noqa: D102
        raise RuntimeError("secret-evil-split")


class EvilDict(dict):
    def items(self):  # noqa: D102
        raise RuntimeError("secret-evil-items")


def test_evil_subclasses_never_crash_or_echo():
    from src.common.lock_value import (
        holder_or_empty,
        lock_name_or_none,
        lock_root_or_none,
        lock_subdir_or_none,
        single_line_or_none,
    )

    assert single_line_or_none(EvilStr("alice")) is None
    assert lock_name_or_none(EvilStr("instance")) is None
    assert lock_subdir_or_none(EvilStr("run")) is None
    assert lock_root_or_none(EvilStr("/tmp/x")) is None
    assert holder_or_empty(EvilDict(pid=1)) == {}
    # nested evil / huge / secret-variant holder fields are bounded
    out = holder_or_empty({
        "pid": 7,
        "pad": "x" * 100000,
        "nested": {"accessToken": "sekret", "ok": "v" * 100000},
        "items": ["y" * 100000] * 50,
    })
    assert out.get("pid") == 7
    assert "sekret" not in str(out)
    assert len(str(out)) <= 8192


def test_instance_lock_symlinks_fail_closed(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_INSTANCE_DIR", raising=False)
    from src.common.instance_lock import InstanceGuardUnavailable, InstanceLock

    victim = tmp_path / "victim.txt"
    victim.write_text("")
    root = tmp_path / "root"
    (root / "run").mkdir(parents=True)
    (root / "run" / "instance.lock").symlink_to(victim)
    lock = InstanceLock(root)
    with pytest.raises(InstanceGuardUnavailable):
        lock.acquire()
    assert victim.read_text() == ""
    assert lock.held is False

    # publish tmp symlink must not overwrite the victim
    (root / "run" / "instance.lock").unlink()
    victim.write_text("ORIGINAL")
    (root / "run" / "instance.json.tmp").symlink_to(victim)
    lock.publish(pid=123, url="http://127.0.0.1:9")
    assert victim.read_text() == "ORIGINAL"
    assert lock.read_holder().get("pid") == 123


def test_holder_read_bounded_duplicate_and_constant_rejected(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_INSTANCE_DIR", raising=False)
    from src.common.instance_lock import InstanceLock

    root = tmp_path / "root"
    (root / "run").mkdir(parents=True)
    lock = InstanceLock(root)
    meta = root / "run" / "instance.json"
    meta.write_text('{"pid":111,"pid":222}')
    assert lock.read_holder() == {}
    meta.write_text('{"pid":1,"started_at":NaN}')
    assert lock.read_holder() == {}
    meta.write_text('{"pid":1,"pad":"' + "x" * 200000 + '"}')
    assert lock.read_holder() == {}
    meta.write_text('{"pid":42,"url":"http://127.0.0.1:9"}')
    assert lock.read_holder()["pid"] == 42


def test_desktop_tampered_depth_and_holder(tmp_path):
    from src.ai.desktop_control.cross_process_lock import DesktopCrossProcessLock

    lock = DesktopCrossProcessLock(tmp_path / "desk")
    lock._depth = "false"  # type: ignore[assignment]
    result = lock.acquire("task-1")
    assert result["holder"]["task_id"] == "task-1"
    assert lock.held is True
    lock._depth = {"x": 1}  # type: ignore[assignment]
    lock.release()  # tampered depth must not strand the OS lock
    assert lock.held is False
    # re-acquire after tamper still works
    lock.acquire("task-2")
    lock.release()
    assert lock.held is False


def test_distributed_bounds_and_tampered_view(tmp_path):
    from src.distribution.lock import DistributedLock

    with pytest.raises(ValueError):
        DistributedLock(retry_count=10 ** 9, directory=str(tmp_path / "a"))
    with pytest.raises(ValueError):
        DistributedLock(node_addrs=["x"] * 1000, directory=str(tmp_path / "b"))
    lock = DistributedLock(directory=str(tmp_path / "c"))

    class View:
        state = "held"
        holder = {"api_key": "sekret"}
        token = "garbage"
        acquired_at = "x"
        expires_at = math.inf
        epoch = {"a": 1}

    status = lock._status(View())  # type: ignore[arg-type]
    assert "sekret" not in str(status)
    assert status["token"] is None
    assert status["holder"] is None
    assert math.isfinite(status["time_remaining_ms"])


def test_instance_tampered_fd_not_held(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_INSTANCE_DIR", raising=False)
    from src.common.instance_lock import InstanceLock

    lock = InstanceLock(tmp_path / "root")
    lock._fd = "false"  # type: ignore[assignment]
    assert lock.held is False
    lock.release()  # must not crash / close a garbage fd
    lock.acquire()
    assert lock.held is True
    lock.release()
    assert lock.held is False
    assert os.path.exists(tmp_path / "root" / "run" / "instance.lock")
