"""Settings residual guards d (settings-check-d 2026-12-27)."""
import json
import os

import pytest

import src.logging_config as lc
from src.common.settings_value import (
    judged_grade, judged_key_status, judged_overrides, judged_path,
    judged_retention_report, judged_voice_fact)
from src.gateway import chat_tool_settings as cts
from src.voice import settings as vs


def test_retention_settings_judged_no_secret_rewrite(tmp_path, monkeypatch):
    target = tmp_path / "ret.json"
    monkeypatch.setenv(lc.RETENTION_SETTINGS_ENV, str(target))
    target.write_text(
        '{"retention_days": 1, "retention_days": 999,'
        ' "api_key": "SECRET1", "junk": [1]}')
    assert lc.retention_limits()[0] != 999  # duplicate keys rejected
    lc.save_retention_limits(5, 1000)
    text = target.read_text()
    assert "SECRET1" not in text and "junk" not in text
    assert lc.retention_limits() == (5, 1000)
    target.write_text('{"retention_days": "false", "api_key": "S"}')
    assert lc.retention_limits()[0] == lc.DEFAULT_RETENTION_DAYS


def test_retention_report_judged_and_tmp_symlink_safe(tmp_path):
    (tmp_path / lc.RETENTION_REPORT_NAME).write_text(json.dumps({
        "api_key": "SECRET2", "retention_days": "false",
        "deleted": [{"name": "x" * 5000, "bytes": "false",
                     "reason": {"api_key": "SECRET3"}}],
        "status": "ok", "report_written": "false"}))
    report = lc.read_retention_report(tmp_path)
    assert "SECRET2" not in json.dumps(report)
    assert "SECRET3" not in json.dumps(report)
    assert report["retention_days"] is None
    assert report["report_written"] is False
    assert len(report["deleted"][0]["name"]) <= 200
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL")
    os.symlink(victim, tmp_path / f".{lc.RETENTION_REPORT_NAME}.tmp")
    assert lc._write_retention_report(tmp_path, {"status": "ok"}) is True
    assert victim.read_text() == "ORIGINAL"
    assert judged_retention_report({"api_key": "S"}) == {
        "generated_at": "", "status": "", "notice": "", "policy": "",
        "retention_days": None, "max_total_bytes": None,
        "env_override": {"retention_days": False,
                         "max_total_bytes": False},
        "kept": [], "deleted": [], "failed": [],
        "total_bytes_before": 0, "total_bytes_after": 0,
        "report_written": False}


def test_env_override_only_when_effective(monkeypatch):
    monkeypatch.setenv(lc.RETENTION_DAYS_ENV, "not-a-number")
    assert lc.retention_env_overrides()["retention_days"] is False
    monkeypatch.setenv(lc.RETENTION_DAYS_ENV, "7")
    assert lc.retention_env_overrides()["retention_days"] is True
    assert lc.retention_limits()[0] == 7


def test_effective_and_web_only_real_true(tmp_path, monkeypatch):
    tid = next(t for t in cts.known_tool_ids()
               if t != cts.WEB_SEARCH_TOOL_ID)
    monkeypatch.setitem(cts.CHAT_TOOL_GRADES, tid, {
        **cts.CHAT_TOOL_GRADES[tid], "default_enabled": "false"})
    path = str(tmp_path / "chat.json")
    assert cts.effective_settings(path)[tid] is False
    assert cts.is_chat_tool_enabled(tid, path=path) is False
    import src.ai.web_research as wr
    monkeypatch.setattr(wr, "enabled", lambda: "false")
    assert cts.is_chat_tool_enabled(cts.WEB_SEARCH_TOOL_ID) is False
    assert cts.effective_settings(path)[cts.WEB_SEARCH_TOOL_ID] is False


def test_voice_fact_and_key_status_judged():
    assert judged_voice_fact(10 ** 5000) == {"kind": "other",
                                             "value": None}
    assert judged_voice_fact(800) == {"kind": "int", "value": "800"}
    assert vs._fact(10 ** 5000)["kind"] == "other"
    status = judged_key_status({
        "id": "m1", "api_key": "SECRET4", "key_present": "false",
        "validity": {"api_key": "SECRET5"}, "period_days": 99999,
        "spend_30d": {"cost": float("nan"), "calls": "false",
                      "api_key": "SECRET6"}})
    assert "SECRET" not in json.dumps(status)
    assert status["key_present"] is False
    assert status["period_days"] is None
    assert status["spend_30d"]["cost"] is None


def test_settings_value_evil_hooks_and_log_usage():
    class EvilPath(os.PathLike):
        def __fspath__(self):
            raise RuntimeError("SECRET7")

    assert judged_path(EvilPath()) is None

    class EvilDict(dict):
        def items(self):
            raise RuntimeError("SECRET8")

    assert judged_overrides(EvilDict(a=True), ["a"]) == {"a": True}

    class EvilStr(str):
        def __len__(self):
            raise RuntimeError("SECRET9")

    grade = judged_grade({"grade": EvilStr("A"),
                          "permissions": [EvilStr("x"), "read"]})
    assert grade["permissions"] == ["read"]
    with pytest.raises(ValueError):
        lc.log_usage({"api_key": "SECRET10"})
