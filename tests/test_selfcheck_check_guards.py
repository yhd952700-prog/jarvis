"""selfcheck-check 守卫：升级自检垃圾形状不崩、不假报、不骑行。"""
from __future__ import annotations

import sqlite3

import pytest

from src.upgrade import selfcheck as sc
from src.upgrade.selfcheck import (
    SelfCheckConfig,
    SelfCheckIssue,
    SelfCheckReport,
    run_self_check,
)


@pytest.fixture(autouse=True)
def _no_frontend(monkeypatch):
    monkeypatch.setattr(sc, "verify_installed",
                        lambda root: (False, {}, "不适用"))


def _db(tmp_path):
    db = tmp_path / "a.db"
    conn = sqlite3.connect(db)
    conn.execute("create table t(x)")
    conn.commit()
    conn.close()
    return db


def test_config_garbage_rejected():
    for kwargs in ({"check_service": "false"},
                   {"busy_timeout_ms": "0; DROP TABLE t"},
                   {"busy_timeout_ms": {"token": "s"}},
                   {"busy_timeout_ms": -1},
                   {"busy_timeout_ms": True},
                   {"service_module": {"token": "s"}},
                   {"service_module": ""},
                   {"service_attr": None},
                   {"startup": "junk"}):
        with pytest.raises((TypeError, ValueError)):
            SelfCheckConfig(**kwargs)
    assert SelfCheckConfig(check_service=False).busy_timeout_ms == 5000


def test_entry_shapes_judged(tmp_path):
    db = _db(tmp_path)
    cfg = SelfCheckConfig(check_service=False)
    # 裸串/单个 Path 是一个路径，不逐字拆
    assert run_self_check(tmp_path, str(db), config=cfg).databases_checked == 1
    assert run_self_check(tmp_path, db, config=cfg).databases_checked == 1
    for root, paths in (({"token": "s"}, []), (tmp_path, [{"token": "s"}]),
                        (tmp_path, None), ("", [])):
        with pytest.raises((TypeError, ValueError)):
            run_self_check(root, paths, config=cfg)
    with pytest.raises((TypeError, ValueError)):
        run_self_check(tmp_path, [], config="junk")


def test_expected_tables_shapes(tmp_path):
    db = _db(tmp_path)
    cfg = SelfCheckConfig(check_service=False)
    report = run_self_check(tmp_path, [db], expected_tables={str(db): "t"},
                            config=cfg)
    assert report.tables_checked == 1 and report.ok
    for expected in ([{"token": "s"}], {str(db): [{"token": "s"}]},
                     {123: ["t"]}, {str(db): [123]}):
        with pytest.raises((TypeError, ValueError)):
            run_self_check(tmp_path, [db], expected_tables=expected, config=cfg)


def test_report_and_issue_cleaned():
    issue = SelfCheckIssue({"token": "s"}, 123, None)
    assert issue.to_dict() == {"kind": "unknown", "path": "", "detail": ""}
    report = SelfCheckReport(
        ok="false", service_checked="false", service_ok="false",
        service_detail={"token": "s"}, databases_checked=float("nan"),
        tables_checked=-3, issues=[{"kind": "x"}, issue],
        frontend_contract={"api_key": "s", "note": "n"},
        checked_at={"token": "s"})
    out = report.to_dict()
    assert out["ok"] is False and out["service_ok"] is False
    assert out["service_checked"] is False and out["service_detail"] == ""
    assert out["databases_checked"] == 0 and out["tables_checked"] == 0
    assert out["issues"] == [issue.to_dict()]
    assert "api_key" not in out["frontend_contract"]
    assert out["checked_at"] == ""


def test_tampered_startup_not_fake_ok(tmp_path, monkeypatch):
    class Fake:
        ok = "false"
        health_path_is_fallback = "false"
        reason = {"token": "s"}
        health_path = "/h"
        startup_seconds = "fast"
        health_body = {"api_contract": {"token": "s"}}

    monkeypatch.setattr(sc, "run_startup_check", lambda *a, **k: Fake())
    report = run_self_check(tmp_path, [], config=SelfCheckConfig())
    assert report.ok is False and report.service_ok is False
    assert "token" not in str(report.to_dict())


def test_tampered_verify_installed_not_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(sc, "verify_installed",
                        lambda root: ("false", ["notdict"], {"token": "s"}))
    report = run_self_check(tmp_path, [],
                            config=SelfCheckConfig(check_service=False))
    assert report.ok is False
    assert "token" not in str(report.to_dict())
    monkeypatch.setattr(sc, "verify_installed", lambda root: "junk")
    report = run_self_check(tmp_path, [],
                            config=SelfCheckConfig(check_service=False))
    assert report.ok is False
