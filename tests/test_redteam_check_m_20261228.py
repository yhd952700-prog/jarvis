"""Redteam-check-m: Windows-alias/path identities on approval+budget.

Space/member/oauth/ledger faces already refuse CON/trailing-dot/
ADS/slash ids (space-check-c, redteam-f, oauth-f); approval and
budget accepted them beside the bare identity -- a second
approval identity and a second budget bucket, and on Windows a
device/traversal name.  Unicode-slash namespace prefixes
(human<slash>alice) were likewise a second identity.
"""
from src.common import approval_value as a
from src.common import budget_value as b

ALIAS = ["CON", "con.txt", "nul", "COM1", "alice.", "alice:ads",
         "a/b", "a\\b", "../alice", "human/alice", "agent/alice",
         "human∕alice", "human⁄alice", "human|alice"]


def test_approval_alias_identities_refused():
    for v in ALIAS:
        assert a.space_id_or_none(v) is None, v
        assert a.approval_id_or_none(v) is None, v
        assert a.identity_or_invalid(v) == a.INVALID_IDENTITY, v
    assert a.space_id_or_none("café-space") == "café-space"
    assert a.identity_or_invalid("中文空间") == "中文空间"
    assert a.approval_id_or_none("appr-1") == "appr-1"


def test_approval_binding_and_rule_alias_refused():
    base = {"session_id": "s1", "space_id": "sp1", "bot_key": "bot1",
            "kind": "k", "fingerprint": "fp1",
            "expires_at": 4102444800}
    assert a.binding_record_or_none(base) is not None
    for field in ("session_id", "space_id", "bot_key"):
        for v in ("CON", "alice.", "a/b"):
            assert a.binding_record_or_none(
                {**base, field: v}) is None, (field, v)
    rule = {"rule_id": "r1", "fingerprint": "fp1"}
    assert a.rule_record_or_none(rule) is not None
    assert a.rule_record_or_none({**rule, "rule_id": "CON"}) is None
    out = a.rule_record_or_none(
        {**rule, "created_by": "alice.", "source_approval_id": "a/b"})
    assert out["created_by"] == "" and out["source_approval_id"] == ""


def test_budget_alias_identities_refused():
    for v in ALIAS:
        assert b.id_or_none(v) is None, v
        assert b.task_id_or_none(v) is None, v
        assert b.reservation_id_or_none(v) is None, v
    assert b.id_or_none("café") == "café"
    assert b.task_id_or_none("task-1") == "task-1"
    assert b.seq_tag_or_empty("CON") == ""
    row = b.judged_release_row(
        {"extra_cost": 5, "expires_at": "2099-01-01T00:00:00",
         "id": "CON"})
    assert "id" not in row


def test_prior_rounds_still_closed():
    # redteam e/h/j: reserved + namespace-colon identities.
    for v in ("null", "human:alice", "agent:alice", "space:alice"):
        assert a.identity_or_invalid(v) == a.INVALID_IDENTITY, v
        assert b.id_or_none(v) is None, v
    assert a.identity_or_invalid("alice") == "alice"
    assert b.id_or_none("alice") == "alice"


def test_exact_token_alias_refused():
    for v in ALIAS:
        assert a.exact_token_or_empty(v) == "", v
    assert a.exact_token_or_empty("ai_gate") == "ai_gate"
    assert a.exact_token_or_empty("workflow.approved") == \
        "workflow.approved"
