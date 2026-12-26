"""Deliverable-check guards (20261226)."""
from src.common.deliverable_value import artifact_keys
from src.gateway.task_ledger import task_outcome, verification_conclusion
from src.artifacts.report import _execution_facts, status_label


def test_artifact_keys_reject_fake_evidence():
    assert artifact_keys([float("nan"), float("inf"), True, None]) == []
    assert artifact_keys([{1: "a", "b": 2}]) == []
    d = {}; d["x"] = d
    assert artifact_keys([d]) == []
    assert artifact_keys([{"blob": {1, 2}}]) == []
    assert artifact_keys(["x" * 200000]) == []
    assert artifact_keys(["a.pdf", {"path": "a.pdf"}, {"name": "b.md"}]) == ["a.pdf", "b.md"]


def test_outcome_shapes_fail_closed():
    assert task_outcome(None)["state"] == "unknown"
    out = task_outcome({"status": ["completed"], "result_text": "y" * 200000})
    assert out["state"] == "unknown" and len(out["result_text"]) <= 20000
    out = task_outcome({"status": "completed", "steps": [
        {"kind": "Peer_Review", "artifacts": ["review.pdf"]}]})
    assert out["artifacts"] == []


def test_verification_attempt_count_safe():
    for bad in ("abc", -5, True, float("nan")):
        c = verification_conclusion({"status": "completed", "attempt_count": bad})
        assert c["basis_counts"]["attempts"] == 0
    assert verification_conclusion(
        {"status": "completed", "attempt_count": 3})["basis_counts"]["attempts"] == 3


def test_report_journal_facts_safe():
    class J:
        def events(self, i): return "abc"
        def failed_task_names(self, i): return ["b", 1]
    assert _execution_facts(J(), "e1") == {"events": [], "failed_tasks": ["b"]}
    class E:
        payload = {"failed": True, "status": "completed"}
        event_type = "execution_completed"
    class J2:
        def events(self, i): return [E()]
        def failed_task_names(self, i): return []
    assert _execution_facts(J2(), "e1")["events"][0]["failed_positive"] is False
    assert status_label(["x"]) == "未知"
