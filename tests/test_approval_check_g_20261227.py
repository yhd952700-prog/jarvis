"""approval-check-g: invisible identity suffixes, binding/rule time
consistency, decision-extra secret keys beyond scan slice, host
source canonicalisation, scope agent shadowing."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common import approval_value as a

SECRET = "sk-" + "a" * 24
PAST = 1700000000.0
FUTURE = 4102444800.0


def test_invisible_suffixes_refused():
    for ch in ("\u2028", "\u2029", "\u034f", "\ufe0f",
               "\U000e0100", "\U000e0041", "\u00ad", "\u061c"):
        assert a.subject_or_none("al" + ch + "ice") is None
        assert a.identity_or_invalid("alice" + ch) == a.INVALID_IDENTITY
        assert a.approval_id_or_none("id" + ch + "x") is None
        assert a.exact_token_or_empty("tok" + ch) == ""
        assert a.targets_or_none(["t" + ch]) is None
        assert a.space_id_or_none("sp" + ch + "ace") is None
    assert a.action_or_none("do\u2029it") is None
    assert a.binding_record_or_none(
        {"kind": "k\u202e", "fingerprint": "f",
         "expires_at": PAST}) is None
    # legitimate faces survive: ZWNJ name, emoji VS in body/presentation
    assert a.subject_or_none("a\u200cb") == "a\u200cb"
    assert a.action_or_none("ship it \u2764\ufe0f")
    assert a.presentation_text_or_empty("ok \u2764\ufe0f")


def test_binding_time_consistency():
    base = {"kind": "k", "fingerprint": "f", "expires_at": PAST + 100}
    assert a.binding_record_or_none(
        {**base, "created_at": PAST + 200}) is None
    assert a.binding_record_or_none(
        {**base, "consumed": False, "consumed_at": PAST}) is None
    assert a.binding_record_or_none(
        {**base, "created_at": PAST, "consumed": True,
         "consumed_at": PAST - 100}) is None
    assert a.binding_record_or_none(
        {**base, "created_at": FUTURE,
         "expires_at": FUTURE}) is None
    ok = a.binding_record_or_none(
        {**base, "created_at": PAST, "consumed": True,
         "consumed_at": PAST + 50})
    assert ok and ok["consumed"] is True


def test_targets_deduped_and_rule_bounds():
    assert a.targets_or_none(["b", "a", "b", " a "]) == ["a", "b"]
    rule = a.rule_record_or_none(
        {"rule_id": "r", "fingerprint": "f",
         "targets": ["b", "a", "b"], "amount_cap": 1e308,
         "created_at": FUTURE})
    assert rule["targets"] == ["a", "b"]
    assert rule["amount_cap"] == a.INVALID_IDENTITY
    assert "created_at" not in rule
    ok = a.rule_record_or_none(
        {"rule_id": "r", "fingerprint": "f", "amount_cap": 50,
         "created_at": PAST})
    assert ok["amount_cap"] == 50.0 and ok["created_at"] == PAST


def test_decision_extra_secret_keys_and_full_scan():
    assert a.decision_extra_or_none({SECRET: "x"}) is None
    assert a.decision_extra_or_none(
        {"items": ["ok"] * 64 + [SECRET]}) is None
    nested = {f"k{i}": "ok" for i in range(64)}
    nested["zz"] = SECRET
    assert a.decision_extra_or_none({"m": nested}) is None
    assert a.decision_extra_or_none({"m": {SECRET: "x"}}) is None
    assert a.decision_extra_or_none({"path": "/tmp/x"}) == {
        "path": "/tmp/x"}


def test_host_source_canonical_and_scope_shadow():
    clean = a.host_summary_clean(
        {"command": "ls", "actor": "alice",
         "source": " owner_direct "})
    assert clean["source"] == "owner_direct"
    assert a.scope_is_valid(
        {"agent_id": 0, "proposer": "alice", "targets": []}) is False
    assert a.scope_is_valid(
        {"agent_id": "", "proposer": "alice", "targets": []}) is True
    assert a.scope_is_valid(
        {"proposer": "alice", "targets": []}) is True
