"""死亡报告的监管器侧端到端模拟：kill -9 / SIGTERM 优雅停 / OOM 式冲高后被杀。

三类模拟都在真实子进程上验证（不是同进程 mock），报告由监管侧写：
- kill -9：外部 SIGKILL，进程健康、无已知 killer → 定位（死因即 SIGKILL）。
- SIGTERM 优雅停：监管 stop() 发 TERM，子进程捕获后干净退出 → planned 报告。
- OOM 式：子进程 RSS 冲到 ~200MB（上限 100MB），再被 SIGKILL → probable OOM-kill。
另覆盖：非零退出 + 日志尾报错行 → 定位；拉起失败 → 定位；干净退出 →
clean_exit 报告；报告写失败不拖垮监管；supervisor.conf 接线。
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

from src.observability import death_report as dr
from src.workers.process_supervisor import ProcessSupervisor

REPO_ROOT = Path(__file__).resolve().parents[2]

SLEEPER = "import sys, time\nopen(sys.argv[1], 'a').write('start\\n')\ntime.sleep(30)\n"
GRACEFUL_SLEEPER = (
    "import signal, sys, time\n"
    "open(sys.argv[1], 'a').write('start\\n')\n"
    "signal.signal(signal.SIGTERM, lambda s, f: sys.exit(0))\n"
    "time.sleep(30)\n"
)
OOM_SLEEPER = (
    "import sys, time\n"
    "open(sys.argv[1], 'a').write('start\\n')\n"
    "x = bytearray(200 * 1024 * 1024)\n"
    "time.sleep(30)\n"
)
CRASHER = "import sys\nopen(sys.argv[1], 'a').write('start\\n')\nraise RuntimeError('boom')\n"
CLEAN_EXITER = "import sys\nopen(sys.argv[1], 'a').write('start\\n')\n"


def _marker_lines(marker: Path) -> int:
    if not marker.exists():
        return 0
    return len(marker.read_text(encoding="utf-8").splitlines())


def _wait_until(condition, timeout: float = 15.0, interval: float = 0.05) -> bool:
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
    kwargs.setdefault("death_report_dir", tmp_path / "death-reports")
    stdout = kwargs.pop("stdout", subprocess.DEVNULL)
    stderr = kwargs.pop("stderr", subprocess.DEVNULL)
    return ProcessSupervisor(
        command,
        name=name,
        state_dir=tmp_path / "state",
        stdout=stdout,
        stderr=stderr,
        **kwargs,
    )


def _latest(tmp_path: Path, name: str) -> dict | None:
    return dr.latest_report(tmp_path / "death-reports", name)


# -- 模拟 1：kill -9 -----------------------------------------------------------
def test_killed_child_leaves_located_death_report(tmp_path):
    marker = tmp_path / "starts.txt"
    sup = _make_supervisor(
        tmp_path,
        "killed-runner",
        [sys.executable, "-c", SLEEPER, str(marker)],
        process_kind="runner",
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
        assert _wait_until(lambda: _latest(tmp_path, "killed-runner") is not None)
        report = _latest(tmp_path, "killed-runner")
        assert report is not None
        assert dr.validate_report(report) == []
        assert report["kind"] == "runner"
        assert report["pid"] == pid
        assert report["death"]["kind"] == "signal"
        assert report["death"]["signal_number"] == signal.SIGKILL
        assert report["death"]["signal_name"] == "SIGKILL"
        assert report["planned"] is False
        assert report["diagnosis"]["located"] is True
        assert "SIGKILL" in report["diagnosis"]["cause"]
        assert report["rss"]["last_kb"] is not None
        assert report["rss"]["last_kb"] > 0
        assert report["rss"]["peak_kb"] is not None
        assert report["rss"]["peak_kb"] >= report["rss"]["last_kb"]
        assert report["last_heartbeat"]["at"] is not None
        assert "alive, rss_kb=" in str(report["last_heartbeat"]["content"])
        assert report["system"]["loadavg"] is not None
        assert report["uptime_seconds"] is not None
        assert report["uptime_seconds"] >= 0
        status = sup.status()
        assert status["last_death_report"] is not None
        assert Path(status["last_death_report"]).exists()
    finally:
        sup.stop()
        thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome


# -- 模拟 2：SIGTERM 优雅停 ----------------------------------------------------
def test_sigterm_stop_leaves_planned_death_report(tmp_path):
    marker = tmp_path / "starts.txt"
    sup = _make_supervisor(
        tmp_path,
        "graceful-runner",
        [sys.executable, "-c", GRACEFUL_SLEEPER, str(marker)],
        process_kind="runner",
        backoff_base=0.05,
        max_consecutive_failures=5,
    )
    thread, outcome = _run_in_thread(sup)
    assert _wait_until(lambda: _marker_lines(marker) == 1), "child never started"
    pid = sup.child_pid
    assert pid is not None
    sup.stop()
    thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome
    assert _wait_until(lambda: _latest(tmp_path, "graceful-runner") is not None)
    report = _latest(tmp_path, "graceful-runner")
    assert report is not None
    assert dr.validate_report(report) == []
    assert report["pid"] == pid
    assert report["planned"] is True
    assert report["death"]["kind"] == "planned_restart"
    assert report["death"]["exit_code"] == 0
    assert report["death"]["killed_by"] == "process_supervisor (graceful stop)"
    assert report["diagnosis"]["located"] is True
    assert report["diagnosis"]["confidence"] == "certain"
    assert _marker_lines(marker) == 1, "stop() must not trigger another restart"


# -- 模拟 3：OOM 式 RSS 冲高后被杀 ----------------------------------------------
def test_oom_style_rss_spike_then_sigkill_is_probable_oom(tmp_path):
    marker = tmp_path / "starts.txt"
    sup = _make_supervisor(
        tmp_path,
        "oom-runner",
        [sys.executable, "-c", OOM_SLEEPER, str(marker)],
        process_kind="runner",
        backoff_base=0.05,
        max_consecutive_failures=5,
        rss_limit_kb=100_000,
        rss_sample_interval_seconds=0.2,
    )
    thread, outcome = _run_in_thread(sup)
    try:
        assert _wait_until(lambda: _marker_lines(marker) == 1), "child never started"
        pid = sup.child_pid
        assert pid is not None
        assert _wait_until(lambda: (sup._run_rss_last_kb or 0) > 150_000, timeout=15.0), (
            f"RSS never spiked (last sampled: {sup._run_rss_last_kb})"
        )
        os.kill(pid, signal.SIGKILL)
        assert _wait_until(lambda: _marker_lines(marker) == 2), "child was not restarted"
        assert _wait_until(lambda: _latest(tmp_path, "oom-runner") is not None)
        report = _latest(tmp_path, "oom-runner")
        assert report is not None
        assert dr.validate_report(report) == []
        assert report["death"]["signal_number"] == signal.SIGKILL
        assert report["rss"]["limit_kb"] == 100_000
        assert report["rss"]["peak_kb"] is not None
        assert report["rss"]["peak_kb"] > 150_000
        assert report["diagnosis"]["located"] is True
        assert report["diagnosis"]["confidence"] == "probable"
        assert "OOM" in report["diagnosis"]["cause"]
    finally:
        sup.stop()
        thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome


# -- 非零退出 + 日志尾 ----------------------------------------------------------
def test_nonzero_exit_with_log_error_is_located(tmp_path):
    marker = tmp_path / "starts.txt"
    log_path = tmp_path / "child.log"
    log_fh = open(log_path, "w", encoding="utf-8")  # noqa: SIM115 - 测试内显式持有
    sup = _make_supervisor(
        tmp_path,
        "crasher",
        [sys.executable, "-c", CRASHER, str(marker)],
        process_kind="worker",
        backoff_base=0.05,
        max_consecutive_failures=1,
        stdout=log_fh,
        stderr=log_fh,
        log_file=log_path,
    )
    thread, outcome = _run_in_thread(sup)
    thread.join(timeout=15)
    log_fh.close()
    assert outcome.get("rc") == 0, outcome
    assert _marker_lines(marker) == 1
    report = _latest(tmp_path, "crasher")
    assert report is not None
    assert dr.validate_report(report) == []
    assert report["death"]["kind"] == "exit_nonzero"
    assert report["death"]["exit_code"] == 1
    assert any("RuntimeError: boom" in line for line in report["log_tail"])
    assert report["diagnosis"]["located"] is True
    assert "boom" in report["diagnosis"]["cause"]
    assert sup.status()["state"] == "dead"


# -- 拉起失败 / 干净退出 ---------------------------------------------------------
def test_spawn_failure_leaves_death_report(tmp_path):
    sup = _make_supervisor(
        tmp_path,
        "spawn-fail",
        ["/nonexistent/binary-xyz"],
        process_kind="worker",
        backoff_base=0.05,
        max_consecutive_failures=1,
    )
    thread, outcome = _run_in_thread(sup)
    thread.join(timeout=15)
    assert outcome.get("rc") == 0, outcome
    report = _latest(tmp_path, "spawn-fail")
    assert report is not None
    assert dr.validate_report(report) == []
    assert report["death"]["kind"] == "spawn_failed"
    assert report["diagnosis"]["located"] is True
    assert "spawn failed" in report["diagnosis"]["cause"]


def test_clean_exit_leaves_clean_exit_report(tmp_path):
    marker = tmp_path / "starts.txt"
    sup = _make_supervisor(
        tmp_path,
        "clean-runner",
        [sys.executable, "-c", CLEAN_EXITER, str(marker)],
        process_kind="runner",
        backoff_base=0.05,
        max_consecutive_failures=5,
    )
    thread, outcome = _run_in_thread(sup)
    thread.join(timeout=15)
    assert outcome.get("rc") == 0, outcome
    report = _latest(tmp_path, "clean-runner")
    assert report is not None
    assert dr.validate_report(report) == []
    assert report["death"]["kind"] == "clean_exit"
    assert report["diagnosis"]["located"] is True
    assert report["diagnosis"]["cause"] == "clean exit (code 0)"


# -- 报告写失败不拖垮监管 ---------------------------------------------------------
def test_death_report_failure_does_not_break_supervision(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("not a directory", encoding="utf-8")
    marker = tmp_path / "starts.txt"
    sup = _make_supervisor(
        tmp_path,
        "blocked-reporter",
        [sys.executable, "-c", SLEEPER, str(marker)],
        process_kind="runner",
        backoff_base=0.05,
        max_consecutive_failures=5,
        death_report_dir=blocker,
    )
    thread, outcome = _run_in_thread(sup)
    try:
        assert _wait_until(lambda: _marker_lines(marker) == 1), "child never started"
        pid = sup.child_pid
        assert pid is not None
        os.kill(pid, signal.SIGKILL)
        assert _wait_until(lambda: _marker_lines(marker) == 2), (
            "child was not restarted despite death-report failure"
        )
        assert sup.status()["last_death_report"] is None
    finally:
        sup.stop()
        thread.join(timeout=10)
    assert outcome.get("rc") == 0, outcome


# -- 接线：supervisor.conf ---------------------------------------------------------
def test_supervisor_conf_has_death_report_wiring():
    conf = (REPO_ROOT / "config" / "supervisor.conf").read_text(encoding="utf-8")
    # B-09：taskiq worker/runner 程序已删，supervisor 只监管
    # scheduler 单宿主；死亡报告接线只剩 scheduler 一路。
    assert "--kind runner" not in conf
    assert "jarvis-worker" not in conf
    assert "--kind scheduler" in conf
    assert "--death-report-dir /opt/jarvis/data/death-reports" in conf


def test_invalid_process_kind_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="process_kind must be one of"):
        _make_supervisor(tmp_path, "x", [sys.executable, "-c", "pass"], process_kind="nope")


def test_cli_supervise_accepts_kind_and_death_report_dir(tmp_path):
    marker = tmp_path / "starts.txt"
    log_path = tmp_path / "child.log"
    report_dir = tmp_path / "death-reports"
    # 子进程自己把报错行写进日志文件（CLI 不重定向子进程输出，--log-file
    # 只告诉监管去哪里读日志尾；无日志文件时非零退出本应判未定位）。
    crasher = (
        "import sys\n"
        "open(sys.argv[1], 'a').write('start\\n')\n"
        "open(sys.argv[2], 'a').write('RuntimeError: boom\\n')\n"
        "sys.exit(1)\n"
    )
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.workers.process_supervisor",
            "supervise",
            "--name",
            "cli-runner",
            "--kind",
            "runner",
            "--death-report-dir",
            str(report_dir),
            "--log-file",
            str(log_path),
            "--state-dir",
            str(tmp_path / "state"),
            "--backoff-base",
            "0.05",
            "--max-consecutive-failures",
            "1",
            "--",
            sys.executable,
            "-c",
            crasher,
            str(marker),
            str(log_path),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    report = dr.latest_report(report_dir, "cli-runner")
    assert report is not None
    assert dr.validate_report(report) == []
    assert report["kind"] == "runner"
    assert report["death"]["kind"] == "exit_nonzero"
    assert any("RuntimeError: boom" in line for line in report["log_tail"])
    assert report["diagnosis"]["located"] is True
    state = json.loads((tmp_path / "state" / "cli-runner.json").read_text(encoding="utf-8"))
    assert state["last_death_report"] is not None
