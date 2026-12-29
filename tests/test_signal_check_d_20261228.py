"""signal-check-d guards: residual new shapes (2026-12-28).

Probe-proven: giant int crashed float conversion, evil subclass
hooks faked kind/epoch and crashed dict/event faces, split and
encoded secrets rode label/plan/detail/file_path/path/goal,
bidi/PUA text rode, space second spellings posed beside the bare
id, log table unbounded, duplicate signal ids triple-counted,
future timestamps rode, -0.0 rode, shadow kind/verdict/favorable
read as garbage instead of the true word.
"""
from src.common import signal_value as sv

SECRET = "sk-" + "a" * 24
SPLIT = "s,k-" + "a" * 24
ENCODED = "&#115;k-" + "a" * 24


def test_giant_and_evil_numbers_never_crash_or_fake():
    assert sv.judged_timestamp(10**400) is None
    assert sv.epoch_fact(10**400) == "invalid"
    assert sv.judged_timestamp(99999999999.0) is None
    assert sv.epoch_fact(-5) == "invalid"
    assert sv.epoch_fact(0) == 0.0
    evil = type("E", (int,), {"__eq__": lambda s, o: True})()
    assert sv.epoch_fact(evil) == "invalid"
    assert sv.signum_or_none(type("E", (int,), {})(2)) is None
    assert sv.timeout_ms(type("E", (int,), {})(5)) == 200
    row = sv.clean_signal({"kind": "price", "space_id": "s1",
                           "values": [-0.0, 1.0],
                           "created_at": 99999999999.0})
    assert row["values"] == [0.0, 1.0]
    assert row["created_at"] is None


def test_secret_and_invisible_text_never_rides():
    for text in (SECRET, SPLIT, ENCODED, "a\u202eb", "a\ue000b"):
        row = sv.clean_signal({"kind": "price", "space_id": "s1",
                               "label": text, "file_path": "/tmp/" + text})
        assert row["label"] == "" and row["file_path"] == ""
        assert sv.reason_text(text, "fb") == "fb"
        assert sv.path_list(["/tmp/" + text, "/tmp/ok"]) == ["/tmp/ok"]
    finding = sv.clean_finding({
        "space_id": "s1", "verdict": "risk", "reason": SPLIT,
        "plan": ENCODED,
        "detail": {"note": SPLIT, "ok": "100% coverage"}})
    assert finding["reason"] == "" and finding["plan"] == ""
    assert finding["detail"] == {"ok": "100% coverage"}
    assert sv.log_entries({"a": SECRET, "b": "ok"}) == [("b", "ok")]
    assert sv.goal_entries([{"verdict": SECRET, "goal_id": "g1"}]) == []
    # Ordinary prose keeps.
    row = sv.clean_signal({"kind": "price", "space_id": "s1",
                           "label": "100% coverage café ★"})
    assert row["label"] == "100% coverage café ★"


def test_space_second_spellings_refused_bare_keeps():
    for space in ("(alice)", "%61lice", "human:alice", "../alice",
                  ".alice", "alice;rm", "conin$"):
        assert sv.clean_signal(
            {"kind": "price", "space_id": space}) is None
    for space in ("s1", "global_legacy", "café", "sp-a"):
        row = sv.clean_signal({"kind": "price", "space_id": space})
        assert row["space_id"] == space


def test_shadow_vocabulary_reads_true_word():
    row = sv.clean_signal({"kind": "ｐｒｉｃｅ", "space_id": "s1",
                           "favorable": "ｕｐ"})
    assert row["kind"] == "price" and row["favorable"] == "up"
    finding = sv.clean_finding({"space_id": "s1", "verdict": "ｒｉｓｋ"})
    assert finding["verdict"] == "risk"
    entries = sv.goal_entries(
        [{"verdict": "ｏｖｅｒｄｕｅ", "goal_id": "g1"}])
    assert entries[0]["verdict"] == "overdue"
    assert sv.clean_signal({"kind": "junk", "space_id": "s1"}) is None


def test_evil_hooks_and_unbounded_tables():
    class EvilStr(str):
        def strip(self, *a):
            return "price"

    assert sv.clean_signal(
        {"kind": EvilStr("junk"), "space_id": "s1"}) is None

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError("boom")

    assert sv.clean_signal(EvilDict(kind="price", space_id="s1")) is None

    class EvilEvent:
        @property
        def type(self):
            raise RuntimeError("boom")

    assert sv.event_signal_parts(EvilEvent()) is None
    logs = {str(i): "x" for i in range(5000)}
    assert len(sv.log_entries(logs)) <= 1000
    rows = [{"kind": "junk"}] * 3000 + [
        {"kind": "price", "space_id": "s1", "id": "x"},
        {"kind": "price", "space_id": "s1", "id": "x"},
        {"kind": "price", "space_id": "s1", "id": "x"}]
    cleaned = sv.clean_signals(rows)
    assert len(cleaned) == 1 and cleaned[0]["id"] == "x"


def test_event_parts_identity_shapes():
    class Ev:
        type = "task.completed"
        space_id = "s1"
        seq = 3

    assert sv.event_signal_parts(Ev()) == ("task.completed", "s1", 3)
    Ev.space_id = "(alice)"
    assert sv.event_signal_parts(Ev()) is None
    Ev.space_id = "s1"
    Ev.type = "a\u202eb"
    assert sv.event_signal_parts(Ev()) is None
    Ev.type = SECRET
    assert sv.event_signal_parts(Ev()) is None
