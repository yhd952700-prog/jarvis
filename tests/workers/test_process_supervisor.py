"""进程监管（重启 / 退避 / 退避上限）的真实进程验证。

三态全覆盖，且都在真实子进程上验证（不是同进程 mock）：

1. 重启：worker 子进程被 SIGKILL 后，监管自动把它拉起来。
2. 退避：反复崩溃时重启间隔按指数退避增长（base / x2 / x4 …）。
3. 退避上限：连续失败达到上限即停手进死信，不再重启；状态文件与
   死信钩子可查；监管进程自身被重拉后也不因计数清零而热循环。
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from src.workers.process_supervisor import (
    ProcessSupervisor,
    next_delay_seconds,
    read_status,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

# 子进程片段：启动即往 marker 追加一行，之后按剧本走。
MARKER_SLEEPER = "import sys, time\nopen(sys.argv[1], 'a').write('start\\n')\ntime.sleep(30)\n"
MARKER_CRASHER = "import sys\nopen(sys.argv[1], 'a').write('start\\n')\nsys.exit(1)\n"
SLOW_CRASHER = "import sys, time; time.sleep(0.35); sys.exit(1)\n"


def _marker_lines(marker: Path) -> int:
    if not marker.exists():
        return 0
    return len(marker.read_text(encoding="utf-8").splitlines())


def _wait_until(condition, timeout: float = 10.0, interval: float = 0.05) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(interval)
    return False


def _run_in_thread(supervisor: ProcessSupervisor):
    outcome: dict = {}

    def _target() -> None:
        try:
            outcome["rc"] = supervisor.run()
        except BaseException as exc:  # noqa: BLE001 - 把线程内异常带回测试
            outcome["error"] = exc

    thread = threading.Thread(target=_target, daemon=True)
    thread.start()
    return thread, outcome


def _make_supervisor(tmp_path: Path, name: str, command, **kwargs) -> ProcessSupervisor:
    return ProcessSupervisor(
        command,
        name=name,
        state_dir=tmp_path / "state",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        **kwargs,
    )


# -- 纯函数：退避表 -----------------------------------------------------------
def test_next_delay_seconds_exact():
    assert next_delay_seconds(1, base=2.0, multiplier=2.0, max_delay=300.0) == 2.0
    assert next_delay_seconds(2, base=2.0, multiplier=2.0, max_delay=300.0) == 4.0
    assert next_delay_seconds(3, base=2.0, multiplier=2.0, max_delay=300.0) == 8.0
    assert next_delay_seconds(10, base=2.0, multiplier=2.0, max_delay=300.0) == 300.0
    assert next_delay_seconds(2, base=0.5, multiplier=3.0, max_delay=100.0) == 1.5
    assert next_delay_seconds(3, base=0.5, multiplier=3.0, max_delay=100.0) == 4.5
    with pytest.raises(ValueError, match="failures must be >= 1"):
        next_delay_seconds(0)
    with pytest.raises(ValueError, match="backoff delays must be >= 0"):
        next_delay_seconds(1, base=-1.0)
    with pytest.raises(ValueError, match="backoff_multiplier must be >= 1"):
        next_delay_seconds(1, multiplier=0.5)


def test_invalid_supervisor_params(tmp_path):
    with pytest.raises(ValueError, match="command must not be empty"):
        _make_supervisor(tmp_path, "x", [])
    with pytest.raises(ValueError, match="name must not be empty"):
        _make_supervisor(tmp_path, "", [sys.executable, "-c", "pass"])
    with pytest.raises(ValueError, match="max_consecutive_failures must be >= 1"):
        _make_supervisor(tmp_path, "x", [sys.executable, "-c", "pass"], max_consecutive_failures=0)
    with pytest.raises(ValueError, match="backoff_multiplier must be >= 1"):
        _make_supervisor(tmp_path, "x", [sys.executable, "-c", "pass"], backoff_multiplier=0.5)
    with pytest.raises(ValueError, match="stop_timeout_seconds must be > 0"):
        _make_supervisor(tmp_path, "x", [sys.executable, "-c", "pass"], stop_timeout_seconds=0)


# -- 态 1：重启 ---------------------------------------------------------------
def test_killed_worker_is_restarted(tmp_path):
    marker = tmp_path / "starts.txt"
    sup = _make_supervisor(
        tmp_path,
        "killed-worker",
        [sys.executable, "-c", MARKER_SLEEPER, str(marker)],
        backoff_base=0.05,
        max_consecutive_failures=5,
    )
    thread, outcome = _run_in_thread(sup)
    try:
        assert _wait_until(lambda: _marker_lines(marker) == 1), "child never started"
        pid = sup.child_pid
        assert pid is not None
        os.kill(pid, signal.SIGKILL)
        assert _wait_until(lambda: _marker_lines(marker) == 2), "child was not restarted"
        status = sup.status()
        assert status["restart_count"] == 1
        assert status["state"] == "running"
        assert "SIGKILL" in (status["last_exit_reason"] or "")
        assert status["consecutive_failures"] == 1
    finally:
        sup.stop()
        thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome
    assert _marker_lines(marker) == 2, "stop() must not trigger another restart"


def test_clean_exit_is_not_restarted(tmp_path):
    marker = tmp_path / "starts.txt"
    sup = _make_supervisor(
        tmp_path,
        "clean-exit",
        [sys.executable, "-c", MARKER_CRASHER.replace("sys.exit(1)", "pass"), str(marker)],
        backoff_base=0.05,
    )
    rc = sup.run()
    assert rc == 0
    assert _marker_lines(marker) == 1
    status = sup.status()
    assert status["restart_count"] == 0
    assert status["state"] == "stopped"
    assert status["consecutive_failures"] == 0


def test_stop_terminates_child_without_restart(tmp_path):
    marker = tmp_path / "starts.txt"
    sup = _make_supervisor(
        tmp_path,
        "stop-test",
        [sys.executable, "-c", MARKER_SLEEPER, str(marker)],
        backoff_base=0.05,
    )
    thread, outcome = _run_in_thread(sup)
    try:
        assert _wait_until(lambda: _marker_lines(marker) == 1), "child never started"
        sup.stop()
        thread.join(timeout=10)
        assert not thread.is_alive(), "supervisor did not stop"
    finally:
        sup.stop()
        thread.join(timeout=5)
    assert outcome.get("rc") == 0, outcome
    assert _marker_lines(marker) == 1
    assert sup.status()["state"] == "stopped"


# -- 态 2：退避 ---------------------------------------------------------------
def test_backoff_grows_between_restarts(tmp_path):
    sup = _make_supervisor(
        tmp_path,
        "backoff-grow",
        [sys.executable, "-c", "import sys; sys.exit(1)"],
        backoff_base=0.1,
        backoff_multiplier=2.0,
        backoff_max=10.0,
        max_consecutive_failures=100,
    )
    thread, outcome = _run_in_thread(sup)
    try:
        assert _wait_until(lambda: sup.restart_count >= 3), "fewer than 3 restarts"
        delays = [
            entry["delay_seconds"]
            for entry in sup.status()["history"]
            if entry["event"] == "backoff"
        ]
        assert delays[:3] == pytest.approx([0.1, 0.2, 0.4])
    finally:
        sup.stop()
        thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome


def test_stable_run_resets_consecutive_failures(tmp_path):
    sup = _make_supervisor(
        tmp_path,
        "stable-reset",
        [sys.executable, "-c", SLOW_CRASHER],
        backoff_base=0.1,
        backoff_multiplier=2.0,
        backoff_max=10.0,
        max_consecutive_failures=5,
        stable_seconds=0.2,
    )
    thread, outcome = _run_in_thread(sup)
    try:
        assert _wait_until(lambda: sup.restart_count >= 2), "fewer than 2 restarts"
        delays = [
            entry["delay_seconds"]
            for entry in sup.status()["history"]
            if entry["event"] == "backoff"
        ]
        assert len(delays) >= 2
        assert delays == pytest.approx([0.1] * len(delays))
        assert sup.status()["consecutive_failures"] == 1
    finally:
        sup.stop()
        thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome


def test_audit_sink_receives_restart_events(tmp_path):
    seen: list = []

    def _sink(action, outcome, details):
        seen.append((action, outcome))

    sup = _make_supervisor(
        tmp_path,
        "audit-test",
        [sys.executable, "-c", "import sys; sys.exit(1)"],
        backoff_base=0.05,
        max_consecutive_failures=100,
        audit_sink=_sink,
    )
    thread, outcome = _run_in_thread(sup)
    try:
        assert _wait_until(lambda: sup.restart_count >= 1), "no restart happened"
    finally:
        sup.stop()
        thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome
    actions = [action for action, _ in seen]
    assert "supervisor.start" in actions
    assert "supervisor.restart" in actions


# -- 态 3：退避上限 / 死信 -----------------------------------------------------
def test_repeated_crashes_hit_cap_and_dead_letter(tmp_path):
    marker = tmp_path / "starts.txt"
    dead_letters: list = []
    sup = _make_supervisor(
        tmp_path,
        "cap-test",
        [sys.executable, "-c", MARKER_CRASHER, str(marker)],
        backoff_base=0.05,
        backoff_multiplier=2.0,
        max_consecutive_failures=3,
    )
    sup.on_dead_letter(dead_letters.append)
    thread, outcome = _run_in_thread(sup)
    thread.join(timeout=10)
    assert not thread.is_alive(), "supervisor did not stop after hitting the cap"
    assert outcome.get("rc") == 0, outcome
    assert _marker_lines(marker) == 3, "cap=3 means 1 initial spawn + 2 restarts"
    status = sup.status()
    assert status["state"] == "dead"
    assert status["restart_count"] == 2
    assert status["consecutive_failures"] == 3
    assert status["dead_lettered_at"] is not None
    assert "exit code 1" in (status["last_exit_reason"] or "")
    assert len(dead_letters) == 1
    assert dead_letters[0]["state"] == "dead"
    # 上限耗尽后不再重启：多等一阵，启动次数纹丝不动。
    time.sleep(0.5)
    assert _marker_lines(marker) == 3
    # 状态文件可查：与内存状态一致。
    on_disk = read_status(tmp_path / "state", "cap-test")
    assert on_disk is not None
    assert on_disk["state"] == "dead"
    assert on_disk["restart_count"] == 2
    assert on_disk["consecutive_failures"] == 3


def test_dead_state_is_not_respawned_after_supervisor_restart(tmp_path):
    marker = tmp_path / "starts.txt"
    first = _make_supervisor(
        tmp_path,
        "dead-resume",
        [sys.executable, "-c", MARKER_CRASHER, str(marker)],
        backoff_base=0.05,
        max_consecutive_failures=1,
    )
    thread, outcome = _run_in_thread(first)
    thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome
    assert first.status()["state"] == "dead"
    assert _marker_lines(marker) == 1

    # 监管进程自身被重拉：同一 name + 同一 state-dir，必须直接认死信，不拉起。
    marker.unlink()
    second = _make_supervisor(
        tmp_path,
        "dead-resume",
        [sys.executable, "-c", MARKER_SLEEPER, str(marker)],
        backoff_base=0.05,
        max_consecutive_failures=1,
    )
    assert second.run() == 0
    assert not marker.exists()
    assert second.status()["state"] == "dead"


def test_spawn_failure_counts_toward_cap(tmp_path):
    sup = _make_supervisor(
        tmp_path,
        "spawn-fail",
        ["/nonexistent/binary-xyz"],
        backoff_base=0.05,
        max_consecutive_failures=2,
    )
    thread, outcome = _run_in_thread(sup)
    thread.join(timeout=10)
    assert not thread.is_alive(), "supervisor did not stop after spawn failures"
    assert outcome.get("rc") == 0, outcome
    status = sup.status()
    assert status["state"] == "dead"
    assert status["restart_count"] == 1
    assert "spawn failed" in (status["last_exit_reason"] or "")


# -- CLI ----------------------------------------------------------------------
def test_status_cli_reads_state_file(tmp_path):
    sup = _make_supervisor(
        tmp_path,
        "cli-status",
        [sys.executable, "-c", "import sys; sys.exit(1)"],
        backoff_base=0.05,
        max_consecutive_failures=1,
    )
    assert sup.run() == 0
    assert sup.status()["state"] == "dead"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.workers.process_supervisor",
            "status",
            "--name",
            "cli-status",
            "--state-dir",
            str(tmp_path / "state"),
        ],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["state"] == "dead"
    missing = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.workers.process_supervisor",
            "status",
            "--name",
            "no-such-program",
            "--state-dir",
            str(tmp_path / "state"),
        ],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert missing.returncode == 1


def test_cli_supervise_restarts_killed_child(tmp_path):
    marker = tmp_path / "starts.txt"
    state_dir = tmp_path / "state"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "src.workers.process_supervisor",
            "supervise",
            "--name",
            "cli-worker",
            "--state-dir",
            str(state_dir),
            "--backoff-base",
            "0.05",
            "--max-consecutive-failures",
            "5",
            "--stop-timeout",
            "5",
            "--",
            sys.executable,
            "-c",
            MARKER_SLEEPER,
            str(marker),
        ],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert _wait_until(lambda: _marker_lines(marker) == 1), "CLI child never started"
        state = read_status(state_dir, "cli-worker")
        assert state is not None
        assert state["pid"]
        os.kill(state["pid"], signal.SIGKILL)
        assert _wait_until(lambda: _marker_lines(marker) == 2), "CLI child was not restarted"
        state = read_status(state_dir, "cli-worker")
        assert state is not None
        assert state["restart_count"] == 1
        assert "SIGKILL" in (state["last_exit_reason"] or "")
    finally:
        proc.send_signal(signal.SIGTERM)
        try:
            _, stderr = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            _, stderr = proc.communicate()
            raise AssertionError(f"CLI supervisor did not stop\nstderr={stderr}") from None
    assert proc.returncode == 0, f"CLI supervisor failed rc={proc.returncode}\nstderr={stderr}"
    assert _marker_lines(marker) == 2, "stop must not trigger another restart"


# -- 接线：supervisor.conf -----------------------------------------------------
def test_supervisor_conf_wraps_worker_and_scheduler():
    conf = (REPO_ROOT / "config" / "supervisor.conf").read_text(encoding="utf-8")
    assert "src.workers.runner" in conf
    assert "src.workers.scheduler" in conf
    assert "process_supervisor supervise --name jarvis-worker" in conf
    assert "process_supervisor supervise --name jarvis-scheduler" in conf
