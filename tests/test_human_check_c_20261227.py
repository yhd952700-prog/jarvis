"""Human-check-c 20261227 guard: residual exact/secret/unbounded.

Probe-proven (temp only): empty-person stock waits readable by any
viewer and listed for any owner; invisible format chars posed as
participant identity while ZWNJ was refused; garbage caps crashed
or widened judged_text/judged_limit; evil-eq kind bypassed the
op-log filter; role:/human: wait persons and banana dates rode
out; notice violations unbounded; op-log write face stored secret
verbatim and read ok="false" as True; reliable-operation /
clarify / delegation faces echoed secret shapes.
"""
import json
import types

from src.common import human_value as hv

SECRET = "sk-" + "a" * 24


def test_invisible_identity_and_reserved_participant():
    for ch in ("\u00ad", "\u061c", "\u2060", "\u034f", "\ufe0f",
               "\u2064", "\U000e0041", "\u180e"):
        assert hv.judged_participant_id("alice" + ch) is None, repr(ch)
        assert hv.judged_id("task" + ch) is None, repr(ch)
    # ZWNJ/ZWJ align with principal_or_none (real names keep them).
    assert hv.judged_participant_id("a\u200cb") == "a\u200cb"
    assert hv.judged_participant_id("__unassigned__") is None
    assert hv.judged_participant_id("alice") == "alice"
    # Emoji variation selector stays legal in body text.
    assert hv.judged_text("love \u2764\ufe0f", 100) is not None
    assert hv.judged_text("a\u00adb", 100) is None


def test_garbage_cap_and_limit_default():
    class EvilInt(int):
        def __lt__(self, other):
            raise AssertionError("cap hook ran")

        __gt__ = __lt__

    for cap in (EvilInt(10), True, -1, 0, 10 ** 9, "10", None):
        assert hv.judged_text("hello", cap) is None, repr(cap)
    assert hv.judged_text("hello", 100) == "hello"
    for default in (EvilInt(7), "x", None):
        assert hv.judged_limit("garbage", default) == 50, repr(default)
    assert hv.judged_limit("garbage", -5) == 1
    assert hv.judged_limit("garbage", 10 ** 9) == 1000
    assert hv.judged_limit(5) == 5
    assert hv.judged_limit(10 ** 9) == 1000


def test_op_log_evil_kind_and_notice_cap_and_responsible_scan():
    class EvilEq:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 1

    log = [{"kind": "web", "label": "a"}, {"kind": "shell", "label": "b"}]
    assert hv.clean_op_log(log, EvilEq(), 50) == []
    assert len(hv.clean_op_log(log, "shell", 50)) == 1
    items = [{"kind": "process", "title": f"t{i}", "id": str(i)}
             for i in range(10000)]
    total, by_kind, violations = hv.clean_notice_audit(items, ["done"])
    assert total == 10000 and by_kind == {"process": 10000}
    assert len(violations) <= 1000
    # Stock responsible: garbage head must not wipe later valid ids.
    assert hv.clean_responsible_rows([["x"]] * 50 + ["alice"]) == ["alice"]


def test_clean_wait_person_judged():
    base = {"task_id": "t1", "question": "q?", "context": "ctx"}
    assert hv.clean_wait_record({**base, "person": ""}, "t1") is None
    assert hv.clean_wait_record({**base, "person": "role:admin"}, "t1") is None
    assert hv.clean_wait_record(
        {**base, "person": "__unassigned__"}, "t1") is None
    clean = hv.clean_wait_record(
        {**base, "person": "human:alice", "created_at": "banana"}, "t1")
    assert clean["person"] == "alice"
    assert "created_at" not in clean


def _a2b(tmp_path, monkeypatch, state):
    path = tmp_path / "state.json"
    path.write_text(json.dumps(state), encoding="utf-8")
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(path))
    from src.gateway import a2b
    return a2b, path


def test_empty_person_wait_not_readable_or_listed(tmp_path, monkeypatch):
    a2b, _ = _a2b(tmp_path, monkeypatch, {"human_waits": {
        "t-empty": {"task_id": "t-empty", "question": "q?",
                    "context": "private", "person": "", "approval_id": ""},
        "t-alice": {"task_id": "t-alice", "question": "q?",
                    "context": "ctx", "person": "alice", "approval_id": ""},
    }})
    bob = types.SimpleNamespace(principal="bob", is_root=False)
    assert a2b.human_wait_status("t-empty", viewer=bob)["status"] == \
        "not_waiting"
    assert [w["task_id"] for w in a2b.list_human_waits("bob")] == []
    assert [w["task_id"] for w in a2b.list_human_waits("alice")] == \
        ["t-alice"]


def test_op_log_write_face_and_secret_echoes(tmp_path, monkeypatch):
    a2b, path = _a2b(tmp_path, monkeypatch, {"op_log": []})
    a2b._log_operation("shell", f"label {SECRET}", 1, False,
                       f"failed {SECRET}")
    a2b._log_operation({"x": SECRET}, ["y"], "2", "false", {"z": SECRET})
    raw = path.read_text(encoding="utf-8")
    assert SECRET not in raw
    rows = json.loads(raw)["op_log"]
    assert rows and all(r.get("ok") is not True for r in rows)

    def boom():
        raise RuntimeError(f"boom {SECRET}")

    result = a2b.run_reliable_operation(
        "shell", "lbl", boom, max_attempts=1, sleep=lambda s: None)
    assert SECRET not in json.dumps(result, default=str)
    assert SECRET not in json.dumps(
        a2b.should_clarify(SECRET, confidence=0.1), default=str)
    assert SECRET not in json.dumps(
        a2b.should_clarify({"x": SECRET}, confidence=0.1), default=str)
    assert SECRET not in json.dumps(
        a2b.delegation_status(SECRET), default=str)


def test_delegation_evil_subtree_hook(tmp_path, monkeypatch):
    a2b, _ = _a2b(tmp_path, monkeypatch, {"delegations": []})

    class Viewer:
        principal = "bob"
        is_root = False

        @property
        def subtree(self):
            raise RuntimeError(SECRET)

    # No approval exists; the hook must not crash/throw either way.
    out = a2b.delegation_status("appr-1", viewer=Viewer())
    assert out["status"] == "not_found"
    assert SECRET not in json.dumps(out, default=str)
