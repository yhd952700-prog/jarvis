"""worker / scheduler 入口的真实进程验证（B-09：taskiq 已删）。

1. supervisor 只指向 scheduler 单宿主，runner/scheduler 模块可导入。
2. `python -m src.workers.runner` 在另一个进程里真跑 LocalScheduler
   （心跳审计落库），SIGTERM 优雅停机。
3. scheduler 子进程真跑系统周期作业（recovery_scan 审计）。
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
import time
from pathlib import Path

from src.kernels.audit import AuditStore

REPO_ROOT = Path(__file__).resolve().parents[2]


def _worker_env(tmp_path: Path) -> dict:
    env = os.environ.copy()
    env["JARVIS_TASK_JOURNAL"] = str(tmp_path / "tasks.journal")
    env["JARVIS_WORKSPACE_ROOT"] = str(tmp_path / "workspace")
    env["AUDIT_DB_PATH"] = str(tmp_path / "audit.db")
    env["PYTHONPATH"] = str(REPO_ROOT)
    Path(env["JARVIS_WORKSPACE_ROOT"]).mkdir(parents=True, exist_ok=True)
    return env


def _spawn(module: str, *args: str, env: dict) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-m", module, *args],
        cwd=str(REPO_ROOT), env=env,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def _actions(env: dict) -> set:
    store = AuditStore(env["AUDIT_DB_PATH"])
    return {(e.get("details") or {}).get("action")
            for e in store.query_events(principal_id="jarvis-worker")
            if isinstance(e.get("details"), dict)}


def _wait_action(proc, env, action, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if action in _actions(env):
            return
        if proc.poll() is not None:
            stdout, stderr = proc.communicate()
            raise AssertionError(
                f"process exited early rc={proc.returncode}\n"
                f"stdout={stdout}\nstderr={stderr}")
        time.sleep(0.2)
    raise AssertionError(f"{action} never appeared; got {_actions(env)}")


def _stop(proc):
    proc.terminate()
    try:
        proc.communicate(timeout=20)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()


def test_supervisor_targets_scheduler_only():
    conf = (REPO_ROOT / "config" / "supervisor.conf").read_text(encoding="utf-8")
    assert "src.workers.scheduler" in conf
    assert "jarvis-worker" not in conf
    importlib.import_module("src.workers.runner")
    importlib.import_module("src.workers.scheduler")


def test_runner_hosts_local_scheduler_in_separate_process(tmp_path):
    env = _worker_env(tmp_path)
    proc = _spawn("src.workers.runner", env=env)
    try:
        _wait_action(proc, env, "local_scheduler.heartbeat")
        _wait_action(proc, env, "worker.start")
    finally:
        _stop(proc)
    assert proc.returncode == 0
    actions = _actions(env)
    assert "worker.stop" in actions
    assert "local_scheduler.stop" in actions


def test_scheduler_runs_system_jobs_in_separate_process(tmp_path):
    env = _worker_env(tmp_path)
    env["JARVIS_RECOVERY_SCAN_INTERVAL"] = "5"
    proc = _spawn("src.workers.scheduler", "--poll-interval", "0.2", env=env)
    try:
        _wait_action(proc, env, "recovery_scan.completed")
        _wait_action(proc, env, "scheduler.start")
    finally:
        _stop(proc)
    assert proc.returncode == 0
    assert "scheduler.stop" in _actions(env)
