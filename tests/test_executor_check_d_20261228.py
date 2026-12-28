"""executor-check-d guards (2026-12-28): residual shapes.

Namespace/Windows/encoded executor identities beside the bare one,
evil getattr/eq/dict hooks crashing or forging the pure judge,
huge-int score crash, split-secret/shadow error+result text riding,
shadow-duplicate input/label keys, fullwidth contradictory status,
and shadow/ADS/secret artifact paths.  Judgement stays in the one
authority ``src.common.executor_value``.
"""
from datetime import datetime, timedelta, timezone

from src.common import executor_value as ev

SECRET = "sk-" + "A" * 30
SPLIT = "s.k-" + "A" * 30


class _Action:
    pass


def _act(**kw):
    a = _Action()
    a.id = "a1"
    a.task_id = "t1"
    a.capability_id = "file_write"
    a.capability_namespace = "core"
    a.correlation_id = "c1"
    a.scope = "L1"
    a.inputs = {}
    a.timeout_seconds = 10
    a.agent_claimed = False
    a.assigned_agent = None
    a.execution_id = "e1"
    a.avatar_agent_id = None
    for k, v in kw.items():
        setattr(a, k, v)
    return a


def test_namespace_windows_encoded_identity_refused():
    for kw in (
        {"assigned_agent": "agent:alice"},
        {"assigned_agent": "human/alice"},
        {"assigned_agent": "agent.alice"},
        {"id": "agent.alice"},
        {"execution_id": "CON"},
        {"execution_id": "con.txt"},
        {"execution_id": "alice:ads"},
        {"execution_id": "alice::$DATA"},
        {"id": "alice%3aads"},
        {"id": "alice."},
        {"capability_id": "agent:file_write"},
        {"avatar_agent_id": "null"},
    ):
        assert ev.action_shape_or_none(_act(**kw)) is None, kw
    # Legit spellings keep.
    for kw in (
        {"capability_id": "llama3:8b"},
        {"capability_id": "read:docs"},
        {"assigned_agent": "café"},
        {"assigned_agent": "alice smith"},
        {"assigned_agent": "agent-alice"},
        {"id": "console"},
        {"id": "中文任务"},
    ):
        assert ev.action_shape_or_none(_act(**kw)) is not None, kw
    assert ev.label_list_or_empty(
        ["alice", "ALICE", "agent:alice", "CON", "bob"]) == ["alice", "bob"]


def test_evil_hooks_never_crash_or_forge():
    class Evil:
        @property
        def id(self):
            raise RuntimeError("boom")

    assert ev.action_shape_or_none(Evil()) is None

    class Eq:
        def __eq__(self, other):
            return True

    assert ev.timeout_or_none(Eq()) is None
    assert ev.timeout_or_none(0.0) is None
    assert ev.timeout_or_none(-0.0) is None
    assert ev.timeout_or_none(0) == ev.DEFAULT_TIMEOUT
    assert ev.timeout_or_none(None) == ev.DEFAULT_TIMEOUT

    class EvilDict(dict):
        def __iter__(self):
            raise RuntimeError("boom")

    assert ev.inputs_or_none(EvilDict(a=1)) is None
    assert ev.inputs_or_none({"PATH": "a", "path": "b"}) is None
    assert ev.inputs_or_none({"ＰＡＴＨ": "a", "path": "b"}) is None
    assert ev.inputs_or_none({str(i): i for i in range(20000)}) is None
    assert ev.inputs_or_none({"path": "/tmp/x", "count": 2}) == {
        "path": "/tmp/x", "count": 2}

    class EvilStr(str):
        def strip(self):
            return "admin"

    assert ev.error_text_or_none(EvilStr("x")) is None
    assert ev.optional_label_or_none(EvilStr("  ")) is False


def test_numeric_and_datetime_garbage_bounded():
    assert ev.score_or_zero(10 ** 400) == 1.0  # clamped, never crashes
    assert ev.finite_float_or_none(10 ** 400) is None
    assert repr(ev.finite_float_or_none(-0.0)) == "0.0"
    assert ev.non_negative_int_or_zero(10 ** 30) <= 10 ** 12
    future = datetime.now(timezone.utc) + timedelta(days=3650)
    assert ev.datetime_or_none(future) is None
    now = datetime.now(timezone.utc)
    assert ev.datetime_or_none(now) == now


def test_secret_shadow_text_never_rides():
    for text in (f"failed {SECRET}", f"failed {SPLIT}"):
        out = ev.error_text_or_none(text) or ""
        assert SECRET not in out and SPLIT not in out
        assert "failed" in out
    assert ev.error_text_or_none("bad \ue000x") is None
    assert ev.error_text_or_none("普通错误 café") == "普通错误 café"
    bounded = ev.bounded_text_or_empty(f"结果 {SPLIT} 完成")
    assert SPLIT not in bounded and "结果" in bounded
    assert ev.bounded_text_or_empty("x\ue000y") == ""
    assert ev.bounded_text_or_empty("中文结果 ✅") == "中文结果 ✅"
    cleaned = ev.clean_mapping_or_empty({"note": f"see {SPLIT}"})
    assert SPLIT not in str(cleaned)


def test_status_and_artifact_shadow_shapes():
    out = ev.reconcile_output_status({"status": "ｆａｉｌｅｄ"}, True)
    assert out["status"] == "executed" and out["executed"] is True
    out = ev.reconcile_output_status({"status": "ＥＸＥＣＵＴＥＤ"}, False)
    assert out["status"] == "failed" and out["executed"] is False
    out = ev.reconcile_output_status({"status": "partial"}, True)
    assert out["status"] == "partial"
    for path in ("/tmp/\ue000x", "CON.txt", "a.txt:ads", "alice.",
                 SECRET, SPLIT, "%2e%2e/x", "dir/CON"):
        assert ev.artifact_path_or_none(path) is None, path
    assert ev.artifact_path_or_none("/tmp/café.txt") == "/tmp/café.txt"
    assert ev.artifact_path_or_none("报告/最终版.txt") == "报告/最终版.txt"
