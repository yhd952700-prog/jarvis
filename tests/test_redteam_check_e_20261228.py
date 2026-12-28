"""Redteam-check-e: budget/approval residuals + precrime replay.

Attacker shapes probed temp-only before the fix: reserved
placeholders (null/none/undefined/n/a) rode as budget task/
agent identities while every other authority refuses them;
``human:alice`` rode every approval identity face as a second
identity beside alice (budget already refuses human:);
enclosing marks (U+20D0) and variation selectors rode budget
ids/text/verdict keys and approval identity/subject/target/
token faces (redteam-d fixed member/space only); joiner
suffixes split approval identity tokens; pure-punctuation
targets rode approval target lists.
"""
from src.common import approval_value as a
from src.common import budget_value as b

ME = "\u20d0"
VS = "\ufe0f"
ZWJ = "\u200d"
ZWNJ = "\u200c"


def test_budget_reserved_placeholders_refused():
    for name in ("null", "none", "undefined", "n/a",
                 "NULL", "\uff4eull", "human:alice",
                 "global_legacy", "role:admin"):
        assert b.task_id_or_none(name) is None, name
        assert b.id_or_none(name) is None, name
        assert b.reservation_id_or_none(name) is None, name
    assert b.task_id_or_none("null corp") == "null corp"
    assert b.task_id_or_none("café 团队") == "café 团队"


def test_approval_human_prefix_second_identity_refused():
    assert a.identity_or_invalid("human:alice") == a.INVALID_IDENTITY
    assert a.identity_or_invalid("human\uff1aalice") == a.INVALID_IDENTITY
    assert a.space_id_or_none("human:alice") is None
    assert a.approval_id_or_none("human:alice") is None
    assert a.exact_token_or_empty("human:alice") == ""
    assert a.binding_record_or_none({
        "session_id": "human:alice", "kind": "k",
        "fingerprint": "f", "expires_at": 4102444800}) is None
    rule = a.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "fp1",
        "agent_id": "human:alice"})
    assert rule["agent_id"] == a.INVALID_IDENTITY
    assert a.identity_or_invalid("alice") == "alice"
    assert a.identity_or_invalid("café") == "café"


def test_enclosing_mark_and_vs_shadow_refused():
    assert b.task_id_or_none("alice" + ME) is None
    assert b.task_id_or_none("alice" + VS) is None
    assert b.text_or_empty("alice" + ME) == ""
    assert b.budget_verdict_or_none(
        {"accepted": True, "accepted" + ME: False}) is None
    assert a.identity_or_invalid("alice" + ME) == a.INVALID_IDENTITY
    assert a.space_id_or_none("alice" + ME) is None
    assert a.approval_id_or_none("alice" + ME) is None
    assert a.subject_or_none("Pay alice" + ME) is None
    assert a.targets_or_none(["alice" + ME]) is None
    assert a.exact_token_or_empty("approved" + ME) == ""
    assert a.workflow_status_or_empty("approved" + ME) == ""
    # legitimate faces survive
    assert a.subject_or_none("a" + ZWNJ + "b") == "a" + ZWNJ + "b"
    assert b.task_id_or_none("alice") == "alice"


def test_approval_joiner_identity_and_punct_target_refused():
    assert a.identity_or_invalid("alice" + ZWJ) == a.INVALID_IDENTITY
    assert a.identity_or_invalid("alice" + ZWNJ + "bob") == \
        a.INVALID_IDENTITY
    assert a.space_id_or_none("alice" + ZWJ) is None
    assert a.approval_id_or_none("alice" + ZWJ) is None
    assert a.exact_token_or_empty("approved" + ZWJ) == ""
    assert a.targets_or_none(["!!!"]) is None
    assert a.targets_or_none(["/tmp/report.pdf"]) == ["/tmp/report.pdf"]
    rule = a.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "fp1",
        "targets": ["!!!", "/tmp/report.pdf"]})
    assert rule["targets"] == ["/tmp/report.pdf"]


def test_precrime_replay_still_closed():
    # redteam-b: shadow approver / homoglyph budget bucket
    assert b.task_id_or_none("\u0430lice") is None
    assert b.task_id_or_none("\uff41lice") == "alice"
    assert a.identity_or_invalid("\uff41lice") == "alice"
    assert a.identity_or_invalid("null") == a.INVALID_IDENTITY
    # budget-h: exact+shadow verdict conflict fails closed
    assert b.verdict_accepted(
        {"accepted": True, "\uff41ccepted": False}) is False
    assert b.verdict_accepted({"accepted": True}) is True
    # approval-i: reserved decision keys, shadow identity
    assert a.decision_extra_or_none({"title": "evil"}) is None
    assert a.status_or_none("\u0430pproved") is None
    assert a.stored_risk_level("garbage") == "HIGH"
