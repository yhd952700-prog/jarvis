"""结构化死亡报告（schema v1）的测试：诊断规则 / 写盘 / CLI。

覆盖：
- 字段完整性：build_report 产出的报告含任务要求的全部字段（心跳、
  RSS 峰值与最后采样、系统负载、最后 50 行日志、启动参数与 uptime、
  信号 / 退出码、死因定位结论）。
- schema 校验：有效报告过，缺字段 / 坏枚举不过。
- 诊断规则：planned / SIGKILL / SIGBUS / SIGTERM / 非零退出（有/无日志
  证据）/ 凭空消失（有/无 RSS 证据）/ 拉起失败。
- 写盘：JSON + .md 摘要 + latest 副本；latest_report 回读。
- CLI：write / validate / latest 三子命令。
- 真实进程：kill -9 与 SIGTERM 优雅停的端到端报告（经 build_report，
  监管器侧的同款模拟见 tests/workers/test_death_report_supervisor.py）。
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from src.observability import death_report as dr

REPO_ROOT = Path(__file__).resolve().parents[2]


def _base_report(**overrides):
    kwargs = {
        "kind": "runner",
        "name": "test-runner",
        "pid": 4242,
        "command": ["python3", "-m", "src.workers.runner"],
        "cwd": "/opt/jarvis",
        "started_at": "2026-12-08T15:00:00Z",
        "died_at": "2026-12-08T15:00:10Z",
        "exit_code": 1,
        "log_tail": ["Traceback (most recent call last):", "RuntimeError: boom"],
    }
    kwargs.update(overrides)
    return dr.build_report(**kwargs)


# -- 字段完整性 ---------------------------------------------------------------
def test_build_report_has_every_required_field():
    report = _base_report(
        rss_peak_kb=123456,
        rss_last_kb=120000,
        rss_limit_kb=1258291,
        last_heartbeat_at="2026-12-08T15:00:09Z",
        last_heartbeat_content="alive, rss_kb=120000",
        last_heartbeat_source="supervisor-rss-sample",
    )
    assert dr.validate_report(report) == []
    assert report["schema_version"] == 1
    assert report["kind"] == "runner"
    assert report["name"] == "test-runner"
    assert report["pid"] == 4242
    assert report["command"] == ["python3", "-m", "src.workers.runner"]
    assert report["cwd"] == "/opt/jarvis"
    assert report["uptime_seconds"] == 10.0
    assert report["death"]["exit_code"] == 1
    assert report["death"]["kind"] == "exit_nonzero"
    assert report["rss"]["peak_kb"] == 123456
    assert report["rss"]["last_kb"] == 120000
    assert report["rss"]["limit_kb"] == 1258291
    assert report["system"]["loadavg"] is not None
    assert report["system"]["cpu_count"] is not None
    assert report["system"]["memory_kb"]["total_kb"] is not None
    assert report["system"]["disk"]["free_bytes"] is not None
    assert report["last_heartbeat"]["at"] == "2026-12-08T15:00:09Z"
    assert report["last_heartbeat"]["age_seconds"] == 1.0
    assert report["last_heartbeat"]["content"] == "alive, rss_kb=120000"
    assert report["log_tail"] == ["Traceback (most recent call last):", "RuntimeError: boom"]
    assert report["diagnosis"]["located"] is True
    assert "boom" in report["diagnosis"]["cause"]


def test_build_report_ignores_reused_pid_of_unrelated_live_process():
    # CI 2026-12-22: fictional pid 4242 was a live unrelated process on
    # the runner and its VmHWM (690064) was max()-merged over the
    # caller-supplied peak. A live /proc entry whose start time does
    # not match the reported process is a reused pid, not evidence.
    report = _base_report(
        pid=os.getpid(),
        rss_peak_kb=123456,
        rss_last_kb=120000,
    )
    assert report["rss"]["peak_kb"] == 123456
    assert report["rss"]["last_kb"] == 120000
    assert report["command"] == ["python3", "-m", "src.workers.runner"]
    assert report["cwd"] == "/opt/jarvis"


def test_build_report_defaults_survive_without_optional_fields():
    report = dr.build_report(kind="gateway", name="gw-18991")
    assert dr.validate_report(report) == []
    assert report["pid"] is None
    assert report["death"]["kind"] == "vanished"
    assert report["diagnosis"]["located"] is False
    assert report["last_heartbeat"]["at"] is None
    assert report["log_tail"] == []
    assert report["rss"]["peak_kb"] is None


def test_build_report_rejects_unknown_kind_and_death_kind():
    with pytest.raises(ValueError, match="unknown process kind"):
        dr.build_report(kind="nope", name="x")
    with pytest.raises(ValueError, match="unknown death kind"):
        dr.build_report(kind="worker", name="x", death_kind="nope")


# -- schema 校验 ---------------------------------------------------------------
def test_validate_report_catches_missing_fields_and_bad_enums():
    report = _base_report()
    assert dr.validate_report(report) == []
    broken = json.loads(json.dumps(report))
    del broken["diagnosis"]
    assert any("diagnosis" in e for e in dr.validate_report(broken))
    broken = json.loads(json.dumps(report))
    broken["diagnosis"]["confidence"] = "maybe"
    assert any("confidence" in e for e in dr.validate_report(broken))
    broken = json.loads(json.dumps(report))
    broken["schema_version"] = 2
    assert any("schema_version" in e for e in dr.validate_report(broken))
    broken = json.loads(json.dumps(report))
    broken["death"]["kind"] = "mystery"
    assert any("death.kind" in e for e in dr.validate_report(broken))
    assert dr.validate_report("not a dict") == ["report must be a JSON object"]


# -- 诊断规则 ------------------------------------------------------------------
def test_diagnose_planned_restart_is_located():
    diag = dr.diagnose(
        death_kind="planned_restart",
        planned=True,
        reason="rss_limit: 1300000KB > 1258291KB",
    )
    assert diag["located"] is True
    assert diag["confidence"] == "certain"
    assert "rss_limit" in diag["cause"]
    assert diag["follow_up"] == []


def test_diagnose_sigkill_unknown_killer_is_located_but_names_follow_up():
    diag = dr.diagnose(death_kind="signal", signal_number=signal.SIGKILL)
    assert diag["located"] is True
    assert "SIGKILL" in diag["cause"]
    assert "unknown sender" in diag["cause"]
    assert any("dmesg" in f for f in diag["follow_up"])


def test_diagnose_sigkill_with_known_killer_is_certain():
    diag = dr.diagnose(
        death_kind="signal",
        signal_number=signal.SIGKILL,
        killed_by="run_watchdog (start_gw SIGKILL)",
    )
    assert diag["located"] is True
    assert diag["confidence"] == "certain"
    assert "run_watchdog" in diag["cause"]


def test_diagnose_sigkill_with_rss_near_limit_is_probable_oom():
    diag = dr.diagnose(
        death_kind="signal",
        signal_number=signal.SIGKILL,
        rss_peak_kb=1200000,
        rss_limit_kb=1258291,
    )
    assert diag["located"] is True
    assert diag["confidence"] == "probable"
    assert "OOM" in diag["cause"]


def test_diagnose_sigbus_points_at_quota_mmap_failure():
    diag = dr.diagnose(death_kind="signal", signal_number=signal.SIGBUS)
    assert diag["located"] is True
    assert diag["confidence"] == "probable"
    assert "SIGBUS" in diag["cause"]
    assert any("quota" in f for f in diag["follow_up"])


def test_diagnose_sigterm_is_located():
    diag = dr.diagnose(death_kind="signal", signal_number=signal.SIGTERM)
    assert diag["located"] is True
    assert "SIGTERM" in diag["cause"]


def test_diagnose_nonzero_exit_with_log_error_is_located():
    diag = dr.diagnose(
        death_kind="exit_nonzero",
        exit_code=1,
        log_tail=["starting", "Traceback (most recent call last):", "ValueError: bad"],
    )
    assert diag["located"] is True
    assert diag["confidence"] == "probable"
    assert "bad" in diag["cause"]


def test_diagnose_nonzero_exit_without_log_evidence_is_unlocated():
    diag = dr.diagnose(death_kind="exit_nonzero", exit_code=3, log_tail=["starting", "ok"])
    assert diag["located"] is False
    assert diag["confidence"] == "unknown"
    assert "exit code 3" in diag["cause"]


def test_diagnose_vanished_without_evidence_is_unlocated():
    diag = dr.diagnose(death_kind="vanished")
    assert diag["located"] is False
    assert diag["confidence"] == "unknown"
    assert any("dmesg" in f for f in diag["follow_up"])


def test_diagnose_vanished_with_rss_near_limit_is_probable_oom():
    diag = dr.diagnose(
        death_kind="vanished",
        rss_peak_kb=1250000,
        rss_limit_kb=1258291,
    )
    assert diag["located"] is True
    assert diag["confidence"] == "probable"
    assert "OOM" in diag["cause"]


def test_diagnose_spawn_failure_is_located():
    diag = dr.diagnose(death_kind="spawn_failed", spawn_error="[Errno 2] No such file")
    assert diag["located"] is True
    assert "spawn failed" in diag["cause"]


def test_diagnose_clean_exit_is_located():
    diag = dr.diagnose(death_kind="clean_exit", exit_code=0)
    assert diag["located"] is True
    assert "clean exit" in diag["cause"]


# -- 日志尾 / 采样文件 / /proc --------------------------------------------------
def test_tail_log_returns_last_50_lines_and_empty_for_missing(tmp_path):
    log = tmp_path / "app.log"
    log.write_text("\n".join(f"line {i}" for i in range(120)), encoding="utf-8")
    tail = dr.tail_log(log)
    assert len(tail) == 50
    assert tail[0] == "line 70"
    assert tail[-1] == "line 119"
    assert dr.tail_log(tmp_path / "missing.log") == []
    assert dr.tail_log(None) == []


def test_read_sample_file_roundtrip_and_bad_input(tmp_path):
    sample = tmp_path / "gw-18991.sample"
    sample.write_text(
        json.dumps({"port": 18991, "pid": 99, "rss_kb": 500, "peak_rss_kb": 900}),
        encoding="utf-8",
    )
    data = dr.read_sample_file(sample)
    assert data is not None
    assert data["peak_rss_kb"] == 900
    bad = tmp_path / "bad.sample"
    bad.write_text("not json", encoding="utf-8")
    assert dr.read_sample_file(bad) is None
    assert dr.read_sample_file(tmp_path / "missing.sample") is None


def test_build_report_fills_from_sample_file():
    sample = {
        "pid": 777,
        "at": "2026-12-08T15:00:09Z",
        "probe": "200",
        "ready": True,
        "rss_kb": 800,
        "peak_rss_kb": 1500,
    }
    report = dr.build_report(kind="gateway", name="gw-18991", sample=sample)
    assert report["pid"] == 777
    assert report["rss"]["peak_kb"] == 1500
    assert report["rss"]["last_kb"] == 800
    assert report["last_heartbeat"]["at"] == "2026-12-08T15:00:09Z"
    assert "ready=True" in str(report["last_heartbeat"]["content"])


def test_read_proc_snapshot_of_live_process():
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        snap = dr.read_proc_snapshot(proc.pid)
        assert snap is not None
        assert snap["pid"] == proc.pid
        assert snap["ppid"] == os.getpid()
        assert snap["rss_kb"] is not None
        assert snap["rss_kb"] > 0
        assert snap["peak_rss_kb"] is not None
        assert snap["peak_rss_kb"] >= snap["rss_kb"]
        assert snap["started_at"] is not None
        assert "sleep(30)" in " ".join(snap["command"])
    finally:
        proc.kill()
        proc.wait()
    assert dr.read_proc_snapshot(proc.pid) is None


def test_collect_system_snapshot_has_all_sections():
    snap = dr.collect_system_snapshot()
    assert isinstance(snap["loadavg"], list)
    assert len(snap["loadavg"]) == 3
    assert isinstance(snap["cpu_count"], int)
    assert snap["cpu_count"] >= 1
    assert snap["memory_kb"]["total_kb"] is not None
    assert snap["memory_kb"]["total_kb"] > 0
    assert snap["disk"]["total_bytes"] is not None
    assert snap["disk"]["free_bytes"] is not None


def test_default_report_dir_prefers_env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DEATH_REPORT_DIR", str(tmp_path / "reports"))
    assert dr.default_report_dir() == tmp_path / "reports"
    monkeypatch.delenv("JARVIS_DEATH_REPORT_DIR")
    monkeypatch.setenv("JARVIS_DATA_ROOT", str(tmp_path / "data"))
    assert dr.default_report_dir() == tmp_path / "data" / "death-reports"


# -- 写盘 ----------------------------------------------------------------------
def test_write_report_creates_json_md_and_latest(tmp_path):
    report = _base_report()
    path = dr.write_report(tmp_path, report)
    assert path.exists()
    assert path.with_suffix(".md").exists()
    assert "Death report" in path.with_suffix(".md").read_text(encoding="utf-8")
    assert "located" in path.with_suffix(".md").read_text(encoding="utf-8")
    latest = tmp_path / "test-runner-latest.json"
    assert latest.exists()
    assert (tmp_path / "test-runner-latest.md").exists()
    assert "Death report" in (tmp_path / "test-runner-latest.md").read_text(encoding="utf-8")
    assert json.loads(latest.read_text(encoding="utf-8"))["report_id"] == report["report_id"]
    assert dr.latest_report(tmp_path, "test-runner")["report_id"] == report["report_id"]
    assert dr.latest_report(tmp_path, "no-such-name") is None
    # 第二份报告替换 latest，但第一份 JSON 仍在
    second = _base_report(pid=4243, died_at="2026-12-08T15:01:00Z")
    second_path = dr.write_report(tmp_path, second)
    assert second_path != path
    assert path.exists()
    assert dr.latest_report(tmp_path, "test-runner")["pid"] == 4243


def test_write_report_rejects_invalid_report(tmp_path):
    report = _base_report()
    del report["diagnosis"]
    with pytest.raises(ValueError, match="invalid death report"):
        dr.write_report(tmp_path, report)


# -- CLI -----------------------------------------------------------------------
def _run_cli(*args, env=None):
    return subprocess.run(
        [sys.executable, "-m", "src.observability.death_report", *args],
        cwd=str(REPO_ROOT),
        env={**os.environ, **(env or {})},
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_cli_write_validate_latest(tmp_path):
    report_dir = tmp_path / "reports"
    proc = _run_cli(
        "write",
        "--kind",
        "gateway",
        "--name",
        "gw-18991",
        "--pid",
        "12345",
        "--planned",
        "--reason",
        "rss_limit: 1300000KB > 1258291KB",
        "--rss-peak-kb",
        "1300000",
        "--rss-limit-kb",
        "1258291",
        "--report-dir",
        str(report_dir),
        "--writer",
        "run_watchdog",
    )
    assert proc.returncode == 0, proc.stderr
    written = Path(proc.stdout.strip())
    assert written.exists()
    proc = _run_cli("validate", "--report", str(written))
    assert proc.returncode == 0, proc.stderr
    assert "valid" in proc.stdout
    proc = _run_cli("latest", "--report-dir", str(report_dir), "--name", "gw-18991")
    assert proc.returncode == 0, proc.stderr
    latest = json.loads(proc.stdout)
    assert latest["planned"] is True
    assert latest["diagnosis"]["located"] is True
    assert latest["writer"] == "run_watchdog"


def test_cli_validate_rejects_broken_report(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"schema_version": 99}), encoding="utf-8")
    proc = _run_cli("validate", "--report", str(bad))
    assert proc.returncode == 1
    assert "schema_version" in proc.stderr
    proc = _run_cli("latest", "--report-dir", str(tmp_path), "--name", "nobody")
    assert proc.returncode == 1


# -- 真实进程模拟：kill -9 / SIGTERM -------------------------------------------
def test_real_kill_minus_9_produces_located_signal_report(tmp_path):
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(0.5)
    snap = dr.read_proc_snapshot(proc.pid)
    assert snap is not None
    proc.send_signal(signal.SIGKILL)
    returncode = proc.wait()
    assert returncode == -signal.SIGKILL
    report = dr.build_report(
        kind="runner",
        name="killed-runner",
        pid=proc.pid,
        command=snap["command"],
        cwd=snap["cwd"],
        started_at=snap["started_at"],
        rss_peak_kb=snap["peak_rss_kb"],
        rss_last_kb=snap["rss_kb"],
        last_heartbeat_at=snap["started_at"],
        last_heartbeat_content=f"alive, rss_kb={snap['rss_kb']}",
        last_heartbeat_source="supervisor-rss-sample",
        exit_code=None,
        signal_number=-returncode,
        writer="test-harness",
    )
    assert dr.validate_report(report) == []
    assert report["death"]["kind"] == "signal"
    assert report["death"]["signal_number"] == signal.SIGKILL
    assert report["death"]["signal_name"] == "SIGKILL"
    assert report["diagnosis"]["located"] is True
    assert "SIGKILL" in report["diagnosis"]["cause"]
    path = dr.write_report(tmp_path, report)
    assert path.exists()
    assert dr.latest_report(tmp_path, "killed-runner")["pid"] == proc.pid


def test_real_sigterm_graceful_stop_produces_planned_report(tmp_path):
    code = (
        "import signal, sys, time\n"
        "def _h(s, f): sys.exit(0)\n"
        "signal.signal(signal.SIGTERM, _h)\n"
        "time.sleep(30)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", code],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(0.5)
    snap = dr.read_proc_snapshot(proc.pid)
    assert snap is not None
    proc.send_signal(signal.SIGTERM)
    returncode = proc.wait(timeout=10)
    assert returncode == 0
    report = dr.build_report(
        kind="runner",
        name="graceful-runner",
        pid=proc.pid,
        command=snap["command"],
        started_at=snap["started_at"],
        rss_peak_kb=snap["peak_rss_kb"],
        exit_code=returncode,
        planned=True,
        reason="supervisor stop: SIGTERM sent to child process group",
        killed_by="process_supervisor (graceful stop)",
        writer="test-harness",
    )
    assert dr.validate_report(report) == []
    assert report["death"]["kind"] == "planned_restart"
    assert report["planned"] is True
    assert report["diagnosis"]["located"] is True
    assert report["diagnosis"]["confidence"] == "certain"
