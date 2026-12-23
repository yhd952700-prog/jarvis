"""Dual-engine 225A: activity rows judgement TS sole authority."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.dual_engine.activity_rows_judgement import build_request
from src.integrations.openmausbot.activity import (
    ActivityRow,
    describe_tool,
    employee_activity,
    humanize,
    toolkit_name,
)


def test_contract_shape():
    request = build_request(
        "activity_rows", "global_legacy", {"phase": "employee"})
    assert request["method"] == "activity_rows"
    assert request["space_id"] == "global_legacy"


def test_labels():
    assert describe_tool("Bash") == {
        "app": None, "label": "Ran a command",
        "labelKey": "activity.tool.ranCommand"}
    assert describe_tool("coordinate_bots") == {
        "app": None, "label": "Coordinate bots"}
    assert humanize("sendEmail_now") == "Send email now"
    assert humanize("") == ""
    assert humanize("___") == "___"
    assert toolkit_name("GMAIL") == "Gmail"
    assert toolkit_name("TWITTER") == "X"
    assert toolkit_name("SOMETHING") == "Something"


def test_row_shape_and_validation():
    row = ActivityRow(
        at="2026-12-23T00:00:00", thread_id="t-1", tool="Task",
        app="Team", label="Ran a subagent", outcome="ran",
        label_key="activity.tool.ranSubagent", request_id="r-1")
    assert list(row.to_dict()) == [
        "at", "threadId", "tool", "app", "label", "outcome",
        "labelKey", "requestId"]
    with pytest.raises(ValueError, match="unknown activity outcome"):
        ActivityRow(at="", thread_id="", tool="", app=None,
                    label="", outcome="bogus")


def test_employee_activity():
    snap = SimpleNamespace(
        last_event_id="e-9",
        state=SimpleNamespace(value="working"),
        updated_at_iso="2026-12-23T01:02:03",
        task_states={
            "a": {"status": "completed", "task_id": "t-1"},
            "b": {"status": "queued", "task_id": ""},
            "c": {"status": "mystery", "task_id": "t-3"},
        },
        activity={"step": "coordinating"},
        label_zh="工作中",
        last_seq=7,
    )
    out = employee_activity("bot-1", snap)
    assert out["botId"] == "bot-1"
    assert out["state"] == "working"
    assert out["label"] == "工作中"
    assert out["seq"] == 7
    assert [r["outcome"] for r in out["rows"]] == [
        "ran", "waiting", "running", "running"]
    assert out["rows"][0]["requestId"] == "t-1"
    assert "requestId" not in out["rows"][1]
    assert out["rows"][-1]["tool"] == "coordinate_bots"
    assert out["rows"][-1]["summary"] == "coordinating"

    offline = employee_activity("bot-2", SimpleNamespace(
        last_event_id=None, last_seq=-3, updated_at_iso=None))
    assert offline["state"] == "offline"
    assert offline["label"] == "离线"
    assert offline["seq"] == 0
    assert offline["rows"] == []


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.activity_rows_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        describe_tool("Bash")
    with pytest.raises(RuntimeError):
        employee_activity("bot-1", SimpleNamespace(last_event_id=None))
