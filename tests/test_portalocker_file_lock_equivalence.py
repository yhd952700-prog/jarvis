"""portalocker 唯一 OS 文件锁原语：等价/负测（全球扩展第六批分片 B）。

替换前手写原语重复四处（instance_lock / atomic_write.exclusive_file_lock /
distribution.coordination._OsMutex / gateway.ai_management._exclusive_file_lock），
各写 fcntl.flock / msvcrt.locking 分支。本文件钉住各面公共契约，替换后
必须全过；权威钉（portalocker 真 import、四处无手写分支）替换前应红。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _no_instance_dir_override(monkeypatch):
    monkeypatch.delenv("JARVIS_INSTANCE_DIR", raising=False)


# ---------------------------------------------------------------- 权威钉


def test_portalocker_is_the_sole_os_file_lock_primitive():
    import portalocker

    assert portalocker.LOCK_EX is not None
    for rel in (
        "src/common/instance_lock.py",
        "src/common/atomic_write.py",
        "src/distribution/coordination.py",
        "src/gateway/ai_management.py",
    ):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "fcntl" not in text, f"{rel} 仍有手写 fcntl 分支"
        assert "msvcrt" not in text, f"{rel} 仍有手写 msvcrt 分支"
    for rel in (
        "src/common/instance_lock.py",
        "src/common/atomic_write.py",
        "src/distribution/coordination.py",
    ):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "portalocker" in text, f"{rel} 未真接 portalocker"
    # ai_management 不再自带锁实现，委托 common 唯一出口。
    ai = (REPO_ROOT / "src/gateway/ai_management.py").read_text(encoding="utf-8")
    assert "exclusive_file_lock" in ai


# ---------------------------------------------------------------- InstanceLock


def test_instance_lock_busy_probe_release_reacquire(tmp_path):
    from src.common.instance_lock import InstanceLock, InstanceLockBusy

    first = InstanceLock(tmp_path)
    first.acquire()
    first.publish(pid=12345, url="http://127.0.0.1:18080")
    try:
        assert first.held
        second = InstanceLock(tmp_path)
        with pytest.raises(InstanceLockBusy) as caught:
            second.acquire()
        assert caught.value.holder.get("pid") == 12345
        assert "12345" in caught.value.describe()
        assert second.probe() is not None
        # 同一对象重复 acquire 幂等，不自锁。
        first.acquire()
    finally:
        first.release()
    assert not first.held
    assert InstanceLock(tmp_path).probe() is None
    third = InstanceLock(tmp_path)
    third.acquire()
    third.release()


def test_instance_lock_unavailable_dir_fails_closed(tmp_path):
    from src.common.instance_lock import InstanceGuardUnavailable, InstanceLock

    blocker = tmp_path / "run"
    blocker.write_text("not a directory", encoding="utf-8")
    with pytest.raises(InstanceGuardUnavailable):
        InstanceLock(tmp_path).acquire()
    # probe 对不可用如实返回 None（不是"已在运行"）。
    assert InstanceLock(tmp_path).probe() is None


def test_instance_lock_cross_process_contention(tmp_path):
    holder = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import sys,time; sys.path.insert(0, %r);"
            "from src.common.instance_lock import InstanceLock;"
            "lock=InstanceLock(%r); lock.acquire();"
            "print('HELD', flush=True); time.sleep(30)"
            % (str(REPO_ROOT), str(tmp_path)),
        ],
        stdout=subprocess.PIPE,
        text=True,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
    )
    try:
        assert holder.stdout is not None
        assert holder.stdout.readline().strip() == "HELD"
        from src.common.instance_lock import InstanceLock, InstanceLockBusy

        with pytest.raises(InstanceLockBusy):
            InstanceLock(tmp_path).acquire()
    finally:
        holder.terminate()
        holder.wait(timeout=10)
    # 持有者死亡后内核释放，可重新获取（无僵尸锁）。
    lock = InstanceLock(tmp_path)
    lock.acquire()
    lock.release()


# ---------------------------------------------------------------- exclusive_file_lock


def test_exclusive_file_lock_timeout_then_release(tmp_path):
    from src.common.atomic_write import exclusive_file_lock

    lock_path = tmp_path / "store.json.lock"
    with exclusive_file_lock(lock_path, timeout=1.0, description="测试库"):
        with pytest.raises(TimeoutError) as caught:
            with exclusive_file_lock(lock_path, timeout=0.1, description="测试库"):
                pass
        assert "测试库" in str(caught.value)
    with exclusive_file_lock(lock_path, timeout=1.0, description="测试库"):
        pass


def test_exclusive_file_lock_creates_parent_dir(tmp_path):
    from src.common.atomic_write import exclusive_file_lock

    lock_path = tmp_path / "nested" / "deep" / "x.lock"
    with exclusive_file_lock(lock_path, timeout=1.0):
        assert lock_path.exists()


# ---------------------------------------------------------------- coordination _OsMutex


def test_os_mutex_contended_is_retryable_not_unavailable(tmp_path):
    from src.distribution.coordination import _LockContended, _OsMutex

    first = _OsMutex(str(tmp_path), "lease")
    second = _OsMutex(str(tmp_path), "lease")
    with first.locked():
        with pytest.raises(_LockContended):
            with second.locked():
                pass
    with second.locked():
        pass


def test_os_mutex_open_failure_fails_closed(tmp_path):
    from src.distribution.coordination import (
        CoordinationUnavailableError,
        _OsMutex,
    )

    # lock 文件路径的父目录不存在且不可建（父路径是普通文件）。
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    mutex = _OsMutex(str(blocker / "sub"), "lease")
    with pytest.raises(CoordinationUnavailableError):
        with mutex.locked():
            pass


# ---------------------------------------------------------------- ai_management goals 锁


def test_ai_management_goals_lock_timeout_contract(tmp_path):
    from src.gateway.ai_management import _exclusive_file_lock

    lock_path = str(tmp_path / "goals.json.lock")
    with _exclusive_file_lock(lock_path, timeout=1.0):
        with pytest.raises(TimeoutError):
            with _exclusive_file_lock(lock_path, timeout=0.1):
                pass
    with _exclusive_file_lock(lock_path, timeout=1.0):
        pass
