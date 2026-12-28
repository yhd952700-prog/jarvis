"""Human-check-d: shadow/noncharacter/split-secret/evil-key shapes."""
from src.common import human_value as h

SPLIT = "sk- " + "A" * 40


def test_shadow_identity_folds():
    assert h.judged_id("alice\u00a0bob") == "alice bob"
    assert h.judged_id("alice\u3000bob") == "alice bob"
    assert h.judged_id("alice  bob") == "alice bob"
    assert h.judged_participant_id("alice\u00a0bob") == \
        h.judged_participant_id("alice bob")
    rows = h.clean_participant_rows({"participants": {
        "alice bob": {"said": [{"text": "hi"}]},
        "alice\u00a0bob": {"said": [{"text": "yo"}]}}})
    assert len(rows) == 1 and rows[0]["said_count"] == 2


def test_noncharacter_and_no_substance_refused():
    assert h.judged_id("alice\ufdd0") is None
    assert h.judged_id("alice\ufffe") is None
    assert h.judged_participant_id("\ufdd0") is None
    assert h.judged_id("\u0301") is None
    assert h.judged_id("\u200d") is None
    assert h.judged_question("ok?\ufdd0") is None
    assert h.judged_text("hi\ufffe", 100) is None
    # Legal joiner names / emoji text stay.
    assert h.judged_participant_id("a\u200cb") is not None
    assert h.judged_text("family \U0001f468\u200d\U0001f469", 100)


def test_split_secret_refused():
    assert h.judged_id(SPLIT) is None
    assert h.judged_text("key " + SPLIT, 500) is None
    assert h.judged_question("use sk-\u00a0" + "A" * 40 + " ?") is None
    assert h.judged_context(SPLIT) is None
    rows = h.clean_op_log(
        [{"kind": "x", "label": SPLIT, "at": "banana", "ok": True}], "", 10)
    assert rows == []
    total, by_kind, violations = h.clean_notice_audit(
        [{"kind": SPLIT, "title": "t"}], [])
    assert SPLIT not in by_kind
    assert all(v["kind"] != SPLIT for v in violations)


def test_created_at_real_shape():
    base = {"task_id": "t1", "question": "q?", "person": "alice"}
    ancient = h.clean_wait_record(
        {**base, "created_at": "0001-01-01T00:00:00+00:00"}, "t1")
    assert "created_at" not in ancient
    bare = h.clean_wait_record({**base, "created_at": "2020-01-01"}, "t1")
    assert "created_at" not in bare
    good = h.clean_wait_record(
        {**base, "created_at": "2026-12-27T10:00:00+00:00"}, "t1")
    assert good["created_at"] == "2026-12-27T10:00:00+00:00"
    # op-log at is a timestamp, not free text
    rows = h.clean_op_log(
        [{"kind": "x", "label": "l", "at": "banana"}], "", 10)
    assert "at" not in rows[0]


def test_evil_keys_never_hook():
    class Evil(str):
        __hash__ = str.__hash__
        def __eq__(self, other):
            raise RuntimeError("hook")
    assert h.clean_participant_rows(
        {"participants": {Evil("alice"): {"said": []}}}) == []
    rows = h.clean_op_log([{Evil("kind"): "x", "label": "l"}], "", 10)
    assert rows == []
    assert h.clean_wait_record(
        {Evil("task_id"): "t1", "question": "q?", "person": "alice"},
        "t1") is None
    total, by_kind, _ = h.clean_notice_audit(
        [{Evil("kind"): "x", "title": "t"}], [])
    assert total == 1 and by_kind == {"": 1}


def test_notice_by_kind_bounded():
    items = [{"kind": f"k{i}", "title": "t"} for i in range(5000)]
    total, by_kind, violations = h.clean_notice_audit(items, [])
    assert total == 5000
    assert len(by_kind) <= 1001
    assert sum(by_kind.values()) == 5000
