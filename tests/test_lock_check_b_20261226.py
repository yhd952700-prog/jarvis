"""lock-check-b guards: locking residual shapes fail-closed."""
import json
import os

import pytest

from src.ai.desktop_control.cross_process_lock import (
    DesktopCrossProcessLock,
    is_pid_alive,
)
from src.common.atomic_write import exclusive_file_lock
from src.common.instance_lock import InstanceLock, InstanceLockBusy
from src.distribution.lock import DistributedLock
from src.gateway.idle_lock import _parse_timeout


def test_instance_lock_paths_judged(tmp_path):
    for kwargs in (
        {"name": "../../evil"},
        {"name": ["x"]},
        {"name": ""},
        {"name": "a/b"},
        {"subdir": "../../evil"},
        {"subdir": "/abs"},
        {"subdir": ["run"]},
    ):
        with pytest.raises(ValueError):
            InstanceLock(tmp_path, **kwargs)
    with pytest.raises(ValueError):
        InstanceLock(["x"])
    ok = InstanceLock(tmp_path, subdir="", name="upgrade-op")
    assert ok._lock_path.name == "upgrade-op.lock"


def test_holder_metadata_cleaned_and_read_judged(tmp_path):
    lk = InstanceLock(tmp_path)
    lk.acquire()
    try:
        lk.publish(pid=["x"], url={"token": "sek"}, started_at=float("nan"),
                   token="sek2", task_id="t1")
        meta = json.loads((tmp_path / "run" / "instance.json").read_text())
        assert "sek" not in json.dumps(meta)
        assert meta.get("task_id") == "t1"
    finally:
        lk.release()
    (tmp_path / "run" / "instance.json").write_text('["x"]')
    assert lk.read_holder() == {}
    text = InstanceLockBusy({"pid": ["x"], "url": {"token": "sek"},
                             "started_at": "now\nforged"}).describe()
    assert "sek" not in text and "['x']" not in text and "\n" not in text


def test_pid_shapes_judged():
    assert is_pid_alive(True) is None
    assert is_pid_alive(1.9) is None
    assert is_pid_alive(10 ** 30) is None
    assert is_pid_alive("12x") is None
    assert is_pid_alive(os.getpid()) is True
    assert is_pid_alive(str(os.getpid())) is True


def test_desktop_acquire_shapes_judged(tmp_path):
    lock = DesktopCrossProcessLock(tmp_path)
    with pytest.raises(ValueError):
        lock.acquire(["task"])
    with pytest.raises(ValueError):
        lock.acquire("task", actor={"token": "x"})
    assert not lock.held


def test_distributed_lock_shapes_judged(tmp_path):
    assert DistributedLock(node_addrs="a:1").node_addrs == ["a:1"]
    for kwargs in (
        {"node_addrs": [123]},
        {"lock_timeout": float("nan")},
        {"lock_timeout": -5},
        {"lock_timeout": True},
        {"retry_delay": "x"},
        {"backend": ["file"]},
        {"directory": ["x"]},
    ):
        with pytest.raises(ValueError):
            DistributedLock(**kwargs)
    lock = DistributedLock(directory=str(tmp_path))
    assert lock.acquire(["k"]) == (False, None)
    assert lock.acquire("k", timeout=float("inf")) == (False, None)
    assert lock.acquire("k", timeout=True) == (False, None)
    assert lock.check(["k"]) == (False, None)
    assert lock.release("1", ["k"]) is False
    assert lock.renew("1", "k", "x") is False


def test_file_lock_and_idle_timeout_shapes(tmp_path):
    for bad in (float("nan"), float("inf"), -1, "x", True):
        with pytest.raises(ValueError):
            with exclusive_file_lock(tmp_path / "a.lock", timeout=bad):
                pass
    with exclusive_file_lock(tmp_path / "a.lock", timeout=1):
        pass
    assert _parse_timeout("inf") is None
    assert _parse_timeout("-inf") is None
    assert _parse_timeout("900") == 900
