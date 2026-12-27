"""Human-check 20261227 guard: a2b human-decision waits fail-closed."""
import json
from types import SimpleNamespace

import pytest

import src.gateway.a2b as a2b
import src.gateway.decision_approval as da


@pytest.fixture()
def state_file(tmp_path, monkeypatch):
    path = tmp_path / "a2b_state.json"
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(path))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    return path


def _write(path, waits):
    path.write_text(json.dumps({"human_waits": waits}), encoding="utf-8")


def _fake_approval(monkeypatch, captured):
    def fake(**kw):
        captured.update(kw)
        return {"approval_id": "ap9", "run_id": "r9"}
    monkeypatch.setattr(da, "create_decision_approval", fake)
    monkeypatch.setattr(a2b, "emit_task_event", lambda *a, **k: None)


def test_false_string_root_does_not_bypass_and_secret_not_riding(
        state_file, monkeypatch):
    _write(state_file, {"t1": {
        "task_id": "t1", "question": "q?", "context": "ctx",
        "person": "alice", "approval_id": "ap1", "run_id": "r1",
        "api_key": "SECRET1", "status": "x", "created_at": "2026-01-01"}})
    monkeypatch.setattr(da, "decision_status", lambda _id: None)
    body = a2b.human_wait_status(
        "t1", viewer=SimpleNamespace(principal="mallory", is_root="false"))
    assert body["status"] == "not_waiting"
    assert "SECRET1" not in json.dumps(body) and "ctx" not in json.dumps(body)
    own = a2b.human_wait_status(
        "t1", viewer=SimpleNamespace(principal="alice", is_root=False))
    assert own["question"] == "q?" and "api_key" not in own
    root = a2b.human_wait_status(
        "t1", viewer=SimpleNamespace(principal="boss", is_root=True))
    assert root["question"] == "q?"


def test_tampered_rows_skip_not_crash(state_file, monkeypatch):
    _write(state_file, {
        "t1": {"task_id": "t1", "question": "q?", "context": "",
               "person": "alice", "approval_id": "ap1"},
        "t2": "garbage-row",
        "t3": {"task_id": "t3", "question": {"api_key": "SECRET2"},
               "person": {"x": "SECRET3"}, "approval_id": {"y": 1}},
        "t4": {"task_id": "other", "question": "q4", "person": "alice"},
    })
    monkeypatch.setattr(da, "decision_status", lambda _id: None)
    assert a2b.human_wait_status("t2")["status"] == "not_waiting"
    assert a2b.human_wait_status("t3")["status"] == "not_waiting"
    assert a2b.human_wait_status("t4")["status"] == "not_waiting"
    items = a2b.list_human_waits("alice")
    assert [i["task_id"] for i in items] == ["t1"]
    assert "SECRET" not in json.dumps(items)
    bad = a2b.human_wait_status({"api_key": "SECRET4"})
    assert bad["status"] == "not_waiting"
    assert "SECRET4" not in json.dumps(bad)
    assert a2b.list_human_waits({"api_key": "SECRET5"}) == []


def test_request_rejects_containers_and_huge_before_approval(
        state_file, monkeypatch):
    captured = {}
    _fake_approval(monkeypatch, captured)
    base = dict(task_id="t9", question="q?", context_text="ctx",
                submitted_by="bot-a", owner="alice")
    for patch in ({"task_id": {"api_key": "S"}}, {"question": {"q": "S"}},
                  {"context_text": ["S"]}, {"submitted_by": {"s": "S"}},
                  {"owner": {"o": "S"}}, {"person": ["S"]},
                  {"bot_id": {"b": "S"}}, {"question": "x" * 200000},
                  {"context_text": "y" * 500000}, {"question": "  "},
                  {"owner": "", "person": ""}, {"task_id": "a\nb"}):
        with pytest.raises(ValueError):
            a2b.request_human_decision(**{**base, **patch})
    assert captured == {}


def test_request_happy_path_bounded_record(state_file, monkeypatch):
    captured = {}
    _fake_approval(monkeypatch, captured)
    record = a2b.request_human_decision(
        task_id="t9", question="  选哪个？ ", context_text="背景",
        submitted_by="bot-a", owner="alice", bot_id="bot-a")
    assert record["question"] == "选哪个？"
    assert record["person"] == "alice" and record["status"] == "等你确认"
    assert captured["extra_inputs"]["task_id"] == "t9"
    assert captured["owner_account_id"] == "alice"
    monkeypatch.setattr(da, "decision_status",
                        lambda _id: {"status": "approved"})
    body = a2b.human_wait_status(
        "t9", viewer=SimpleNamespace(principal="alice", is_root=False))
    assert body["status"] == "已批复，可继续"
    assert body["approval_status"] == "approved"


def test_approval_status_garbage_neutral(state_file, monkeypatch):
    _write(state_file, {"t1": {
        "task_id": "t1", "question": "q?", "context": "",
        "person": "alice", "approval_id": "ap1"}})
    monkeypatch.setattr(da, "decision_status",
                        lambda _id: {"status": {"api_key": "SECRET6"}})
    body = a2b.human_wait_status("t1")
    assert "SECRET6" not in json.dumps(body)
    assert body["approval_status"] == ""
