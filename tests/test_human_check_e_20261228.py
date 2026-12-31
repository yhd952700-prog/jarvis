"""Human-check-e: second-identity/labelled/garbage-prefix shapes.

Namespace/wrapped/variant/space-token spellings posed beside the
bare participant/id, labelled bank/pin text rode question/
context/text, and cheap garbage rows ate scan budgets hiding
real participants/responsible/op rows.  Judgement delegates to
the evaluator/mascot authorities; prose/bare email/operation
spellings keep.
"""
from src.common import human_value as h

BAD_IDS = ["account:alice", "tenant:alice", "human\u5bc6alice",
           "\u3010alice\u3011", "alice\u2022bob", "team nu11",
           "teacher account:alice", "nu11", "magiclinkX9f2kQ",
           "bank_account-123456", "my pin is 1234"]


def test_second_identity_ids_refused():
    for bad in BAD_IDS:
        assert h.judged_id(bad) is None, bad
        assert h.judged_participant_id(bad) is None, bad
    assert h.judged_participant_id("global_legacy") is None
    assert h.judged_participant_id("human:alice") == "alice"
    for good in ["alice", "Alice Smith", "read:docs", "llama3:8b",
                 "caf\u00e9", "alice@example.com", "docs/guide",
                 "team.decision", "system.status", "session-1"]:
        assert h.judged_id(good) == good, good
    assert h.judged_participant_id("Alice Smith") == "Alice Smith"


def test_labelled_text_refused():
    for bad in ["my pin is 1234", "credit score 750",
                "\u4fe1\u7528\u5206750", "teacher account:alice"]:
        assert h.judged_question(bad) is None, bad
        assert h.judged_context(bad) is None, bad
        assert h.judged_text(bad, 4000) is None, bad
    for good in ["token count 5", "bank account explained",
                 "alice@example.com", "what should we do?"]:
        assert h.judged_question(good) == good, good
        assert h.judged_text(good, 4000) == good, good


def test_wait_and_participant_faces():
    base = {"task_id": "t1", "question": "ok?", "context": "",
            "person": "alice"}
    assert h.clean_wait_record(
        {**base, "person": "account:alice"}, "t1") is None
    assert h.clean_wait_record(
        {**base, "question": "my pin is 1234"}, "t1") is None
    row = h.clean_wait_record(
        {**base, "approval_id": "magiclinkX9f2kQ"}, "t1")
    assert row is not None and "approval_id" not in row
    rows = h.clean_participant_rows({"participants": {
        "alice": {"said": [{"text": "my pin is 1234"}],
                  "responsible": ["account:bob", "bob"]},
        "account:alice": {"said": [{"text": "hi"}]}}})
    assert [r["name"] for r in rows] == ["alice"]
    assert rows[0]["said_count"] == 0
    assert rows[0]["responsible"] == ["bob"]


def test_garbage_prefix_does_not_hide_real_rows():
    people = {f"junk{i}": "notdict" for i in range(1000)}
    people["alice"] = {"said": [{"text": "hello"}]}
    rows = h.clean_participant_rows({"participants": people})
    assert [r["name"] for r in rows] == ["alice"]
    assert h.clean_responsible_rows(
        ["\u3010x\u3011"] * 1000 + ["alice"]) == ["alice"]
    log = [{"kind": "run", "label": "real"}] + [
        {"kind": "\u3010run\u3011", "label": "junk"}] * 10000
    rows = h.clean_op_log(log, None, 10)
    assert [r["label"] for r in rows] == ["real"]
    assert h.clean_op_log(
        [{"kind": "account:run", "label": "my pin is 1234"}],
        None, 10) == []
