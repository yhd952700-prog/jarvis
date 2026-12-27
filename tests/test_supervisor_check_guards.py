"""supervisor-check guards: process supervisor shapes fail-closed."""
import json
import math

import pytest

from src.workers.process_supervisor import (
    ProcessSupervisor,
    main,
    next_delay_seconds,
    read_status,
)


def _sup(tmp_path, **kw):
    kw.setdefault("name", "jarvis-worker")
    kw.setdefault("state_dir", tmp_path)
    return ProcessSupervisor(["true"], **kw)


def test_name_traversal_and_container_rejected(tmp_path):
    for bad in ("../escape", "..", ".", "a/b", "a\\b", "", "  ",
                {"token": "x"}, ["x"], 123, True, "a\nb", ".hidden",
                "x" * 200):
        with pytest.raises(ValueError):
            _sup(tmp_path, name=bad)
    assert _sup(tmp_path, name="jarvis-worker_1.2").name == "jarvis-worker_1.2"
    # read_status must not escape the state dir or echo garbage shapes
    (tmp_path / "ok.json").write_text(json.dumps({"state": "dead"}))
    assert read_status(tmp_path, "ok") == {"state": "dead"}
    assert read_status(tmp_path, "../ok") is None
    assert read_status(tmp_path, {"token": "x"}) is None
    (tmp_path / "list.json").write_text(json.dumps(["not", "dict"]))
    assert read_status(tmp_path, "list") is None


def test_bare_string_command_not_split(tmp_path):
    for bad in ("ls -la", b"ls", [{"token": "x"}], [123], [True],
                [""], [], None, {"cmd": "ls"}, ["ok", "a\x00b"]):
        with pytest.raises(ValueError):
            ProcessSupervisor(bad, name="a", state_dir=tmp_path)
    sup = ProcessSupervisor(("true", "--flag"), name="a", state_dir=tmp_path)
    assert sup.command == ["true", "--flag"]


def test_count_and_duration_garbage_rejected(tmp_path):
    for bad in ("3", True, 2.9, 0, -1, 10**18, float("nan")):
        with pytest.raises(ValueError):
            _sup(tmp_path, max_consecutive_failures=bad)
    for field in ("stable_seconds", "stop_timeout_seconds",
                  "rss_sample_interval_seconds", "backoff_base",
                  "backoff_max", "backoff_multiplier"):
        for bad in (float("nan"), float("inf"), "5", True, {"x": 1}):
            with pytest.raises(ValueError):
                _sup(tmp_path, **{field: bad})
    with pytest.raises(ValueError):
        _sup(tmp_path, stop_timeout_seconds=0)
    with pytest.raises(ValueError):
        _sup(tmp_path, rss_sample_interval_seconds=0)
    sup = _sup(tmp_path, max_consecutive_failures=3, stable_seconds=0)
    assert sup.max_consecutive_failures == 3 and sup.stable_seconds == 0.0
    for bad in ("2", True, 2.5, float("nan")):
        with pytest.raises(ValueError):
            next_delay_seconds(bad)


def test_rss_and_path_and_kind_garbage_rejected(tmp_path):
    for bad in ("100", -5, 0, True, 2.5, float("inf")):
        with pytest.raises(ValueError):
            _sup(tmp_path, rss_limit_kb=bad)
    assert _sup(tmp_path, rss_limit_kb=1024).rss_limit_kb == 1024
    assert _sup(tmp_path).rss_limit_kb is None
    for field in ("state_dir", "death_report_dir", "log_file"):
        for bad in ({"x": 1}, ["x"], 123, "", "a\nb", b"/tmp"):
            with pytest.raises(ValueError):
                _sup(tmp_path, **{field: bad})
    for bad in ({"x": 1}, "banana", "", 123):
        with pytest.raises(ValueError):
            _sup(tmp_path, process_kind=bad)


def test_resume_garbage_rows_do_not_crash_or_ride(tmp_path):
    (tmp_path / "jarvis-worker.json").write_text(json.dumps({
        "state": "backoff", "consecutive_failures": "banana",
        "last_run_seconds": "x"}))
    assert _sup(tmp_path)._resume_consecutive() == 0
    (tmp_path / "jarvis-worker.json").write_text(json.dumps({
        "state": "backoff", "consecutive_failures": 3,
        "last_run_seconds": float("inf")}))
    assert _sup(tmp_path)._resume_consecutive() == 3
    (tmp_path / "jarvis-worker.json").write_text(json.dumps({
        "state": "dead", "consecutive_failures": {"token": "x"},
        "last_exit_reason": {"token": "y"}, "last_exit_code": "boom",
        "dead_lettered_at": ["z"]}))
    sup = _sup(tmp_path)
    assert sup._resume_consecutive() is None
    status = sup.status()
    assert status["consecutive_failures"] == 0
    assert status["last_exit_reason"] is None
    assert status["last_exit_code"] is None
    assert status["dead_lettered_at"] is None
    (tmp_path / "jarvis-worker.json").write_text(json.dumps(["not", "dict"]))
    assert _sup(tmp_path)._resume_consecutive() == 0


def test_env_garbage_falls_back_to_default(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_SUPERVISOR_BACKOFF_BASE_SECONDS", "banana")
    monkeypatch.setenv("JARVIS_SUPERVISOR_MAX_CONSECUTIVE_FAILURES", "1e400")
    monkeypatch.setenv("JARVIS_SUPERVISOR_STABLE_SECONDS", "nan")
    monkeypatch.setenv("JARVIS_SUPERVISOR_RSS_LIMIT_KB", "-5")
    # status mode exercises env-free path; supervise with clean-exit child
    rc = main(["supervise", "--name", "envtest", "--state-dir",
               str(tmp_path), "--", "true"])
    assert rc == 0
    state = read_status(tmp_path, "envtest")
    assert state["state"] == "stopped"
    assert math.isfinite(state["last_run_seconds"])
