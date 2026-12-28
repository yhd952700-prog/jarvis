"""Human-check-b 20261227 guard: a2b people surfaces fail-closed."""
import json
from types import SimpleNamespace

import pytest

import src.gateway.a2b as a2b
import src.gateway.a2a as a2a
import src.gateway.decision_approval as da


@pytest.fixture()
def state_file(tmp_path, monkeypatch):
    path = tmp_path / "a2b_state.json"
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(path))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setattr(da, "decision_status", lambda _id: None)
    return path


def _write(path, state):
    path.write_text(json.dumps(state), encoding="utf-8")


def test_wait_person_human_prefix_same_person(state_file):
    _write(state_file, {"human_waits": {"t1": {
        "task_id": "t1", "question": "q?", "context": "ctx",
        "person": "human:alice", "approval_id": "ap1"}}})
    own = a2b.human_wait_status(
        "t1", viewer=SimpleNamespace(principal="alice", is_root=False))
    assert own["question"] == "q?"
    assert [i["task_id"] for i in a2b.list_human_waits("alice")] == ["t1"]
    other = a2b.human_wait_status(
        "t1", viewer=SimpleNamespace(principal="mallory", is_root=False))
    assert other["status"] == "not_waiting"


def test_participants_garbage_neutral_not_crash(state_file):
    _write(state_file, {"participants": {"s1": "garbage"}})
    assert a2b.session_participants("s1")["participants"] == []
    _write(state_file, {"participants": {"s1": {
        "owner": "alice", "session_id": "s1", "participants": {
            "bob": "garbage",
            "carol": {"said": "hello", "responsible": "ops"},
            "dave": {"said": [{"text": "hi"}, "junk",
                              {"text": "x" * 5000}],
                     "responsible": [{"api_key": "SECRET1"}, "ops"]},
        }}}})
    body = a2b.session_participants("s1")
    names = {p["name"]: p for p in body["participants"]}
    assert "bob" not in names
    assert names["carol"]["said_count"] == 0
    assert names["carol"]["responsible"] == []
    assert names["dave"]["said_count"] == 1
    assert names["dave"]["last_said"] == "hi"
    assert names["dave"]["responsible"] == ["ops"]
    assert "SECRET1" not in json.dumps(body)
    bad = a2b.session_participants({"api_key": "SECRET2"})
    assert bad["participants"] == [] and "SECRET2" not in json.dumps(bad)


def test_record_turn_judges_shapes(state_file):
    with pytest.raises(ValueError):
        a2b.record_turn({"api_key": "S"}, "alice", "hi")
    with pytest.raises(ValueError):
        a2b.record_turn("s1", {"api_key": "S"}, "hi")
    with pytest.raises(ValueError):
        a2b.record_turn("s1", "alice", {"api_key": "S"})
    with pytest.raises(ValueError):
        a2b.record_turn("s1", "alice", "hi", responsible="ops")
    with pytest.raises(ValueError):
        a2b.record_turn("s1", "alice", "x" * 200000)
    out = a2b.record_turn("s1", "alice", "你好", responsible=["整理"],
                          owner="human:alice")
    assert out["said_count"] == 1 and out["responsible"] == ["整理"]
    # same person other spelling may continue own session
    out = a2b.record_turn("s1", "alice", "继续", owner="alice")
    assert out["said_count"] == 2
    # zero-account standalone root semantics are space_guard's
    # existing口径, not re-judged here.


def test_op_log_garbage_and_limit(state_file):
    _write(state_file, {"op_log": [
        {"kind": "x", "detail": "ok", "api_key": "SECRET3"},
        "garbage",
        {"kind": {"api_key": "SECRET4"}},
        {"kind": "y", "detail": "z" * 5000},
    ]})
    rows = a2b.list_operation_log()
    assert [r["kind"] for r in rows] == ["x"]
    assert "SECRET" not in json.dumps(rows)
    assert a2b.list_operation_log(limit="abc") == rows
    assert a2b.list_operation_log(limit=-5) == rows
    assert a2b.list_operation_log(kind={"api_key": "SECRET5"}) == []
    assert a2b.list_operation_log(kind="x") == rows


def test_audit_notices_garbage(state_file, monkeypatch):
    monkeypatch.setattr(a2a, "load_state", lambda: {"notifications": [
        {"id": "1", "kind": "process", "title": "t" * 5000,
         "owner": "alice"},
        "garbage",
        {"id": "2", "kind": {"api_key": "SECRET6"}, "title": "t"},
        {"id": "3", "kind": "done", "title": "好", "owner": "alice"},
    ]})
    body = a2b.audit_result_only_notices()
    assert body["total"] == 3
    assert "SECRET6" not in json.dumps(body)
    assert all(len(v["title"]) <= 200 for v in body["violations"])
    monkeypatch.setattr(a2a, "load_state",
                        lambda: {"notifications": "garbage"})
    body = a2b.audit_result_only_notices()
    assert body["total"] == 0 and body["violations"] == []


def test_evil_viewer_and_unbounded_list(state_file):
    class Evil:
        @property
        def is_root(self):
            raise RuntimeError("SECRET7")

        @property
        def principal(self):
            raise RuntimeError("SECRET8")

    _write(state_file, {"human_waits": {"t1": {
        "task_id": "t1", "question": "q?", "person": "alice"}}})
    body = a2b.human_wait_status("t1", viewer=Evil())
    assert body["status"] == "not_waiting"
    assert "SECRET" not in json.dumps(body)
    _write(state_file, {"human_waits": {
        f"t{i}": {"task_id": f"t{i}", "question": "q", "person": "alice"}
        for i in range(3000)}})
    assert len(a2b.list_human_waits("alice")) <= 1000
