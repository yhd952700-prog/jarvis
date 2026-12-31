"""redteam-check 守卫：自我红队安检垃圾形状不崩不假报。"""
from __future__ import annotations

import json

import pytest

from src.security import redteam_selfcheck as rt


@pytest.fixture(autouse=True)
def _status_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_REDTEAM_STATUS_PATH",
                       str(tmp_path / "redteam-status.json"))
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB",
                       str(tmp_path / "ledger.db"))


def test_empty_or_garbage_checks_not_fake_pass():
    empty = rt.run_selfcheck(checks={}, create_tasks=False)
    assert empty["checks_run"] == 0
    assert empty["state"] == "error"
    garbage = rt.run_selfcheck(checks=["x"], create_tasks=False)
    assert garbage["state"] == "error"
    assert garbage["checks_run"] == 0
    not_callable = rt.run_selfcheck(checks={"a": "nope"},
                                    create_tasks=False)
    assert not_callable["state"] == "error"
    assert not_callable["errors"] == ["a"]


def test_garbage_check_results_are_errors_not_crashes():
    for raw in ("abc", {"fingerprint": "x"}, None, 42,
                [{"check": {"token": "s"}, "detail": "d",
                  "fingerprint": "f"}],
                [{"check": "c", "detail": ["d"], "fingerprint": "f"}]):
        status = rt.run_selfcheck(checks={"a": lambda raw=raw: raw},
                                  create_tasks=False)
        assert status["state"] == "error", raw
        assert status["findings"] == 0


def test_finding_shape_judged_and_fingerprint_canonical():
    good = rt._finding("cross_space", "洞")
    status = rt.run_selfcheck(
        checks={"a": lambda: [dict(good, fingerprint={"token": "s"})]},
        create_tasks=False)
    assert status["state"] == "findings"
    assert status["finding_checks"] == ["cross_space"]
    with pytest.raises((TypeError, ValueError)):
        rt._finding({"token": "s"}, "d")
    with pytest.raises((TypeError, ValueError)):
        rt._finding("c", ["d"])
    with pytest.raises((TypeError, ValueError)):
        rt._finding("c\nfake", "d")


def test_create_tasks_only_true_true():
    broken = {"a": lambda: [rt._finding("cross_space", "洞")]}
    status = rt.run_selfcheck(checks=broken, create_tasks="false")
    assert status["tasks_created"] == 0
    status = rt.run_selfcheck(checks=broken, create_tasks=True)
    assert status["tasks_created"] == 1


def test_read_status_tampered_never_rides_or_fakes_ok(tmp_path,
                                                      monkeypatch):
    path = tmp_path / "redteam-status.json"
    path.write_text(json.dumps(
        {"state": "ok", "findings": -5, "secret": "s3cr3t",
         "checks_run": "x"}), encoding="utf-8")
    data = rt.read_status()
    assert "secret" not in data
    assert data["state"] != "ok" or data["findings"] == 0
    assert isinstance(data["checks_run"], int)
    path.write_text(json.dumps(["ok"]), encoding="utf-8")
    assert rt.read_status()["state"] == "never_run"
    path.write_text(json.dumps(
        {"state": "ok", "checks_run": 4, "findings": 2,
         "finding_checks": [{"token": 1}, "cross_space"],
         "tasks_created": 0, "errors": "x", "ran_at": "y",
         "duration_seconds": "z"}), encoding="utf-8")
    data = rt.read_status()
    assert data["state"] == "findings"  # 有发现不得报 ok
    assert data["finding_checks"] == ["cross_space"]
    assert data["errors"] == []
    assert data["ran_at"] is None
    assert data["duration_seconds"] is None


def test_container_check_name_does_not_crash_or_ride():
    status = rt.run_selfcheck(
        checks={("token", "s"): lambda: []},
        create_tasks=False)
    assert status["state"] == "error"
    assert "token" not in json.dumps(status)
