"""approval-check-m guard (2026-12-28).

Entity/injection/edge identity second ledger, encoded /
unicode-hyphen secret riding approval faces, decision
payload unsafe int, rule targets garbage-prefix hiding.
"""
import time

from src.common import approval_value as a

SECRET_ENC = [
    "pay %73k-1234567890abcdefghij now",
    "pay sk&#45;1234567890abcdefghij now",
    "pay sk\u20101234567890abcdefghij now",
    "pay sk\u20111234567890abcdefghij now",
]
SHADOW_IDENTITIES = [
    "alice&ampbob", "alice&copybob", "alice;bob",
    "alice,bob", "alice#bob", ".alice", "alice..bob",
    "[alice]", "(alice)", "alice\u3002bob",
]


def test_entity_injection_identity_refused_every_face():
    for value in SHADOW_IDENTITIES:
        assert a.identity_or_invalid(value) == a.INVALID_IDENTITY
        assert a.space_id_or_none(value) is None
        assert a.approval_id_or_none(value) is None
        assert a.exact_token_or_empty(value) == ""
        assert a.targets_or_none([value]) is None
    now = time.time()
    assert a.binding_record_or_none({
        "session_id": "alice&ampbob", "kind": "host",
        "fingerprint": "fp1", "expires_at": now + 3600}) is None
    assert a.rule_record_or_none({
        "rule_id": "alice;bob", "fingerprint": "fp1"}) is None
    for keep in ("AT&T", "café", "alice.bob", "alice@bob",
                 "alice_bob-1"):
        assert a.identity_or_invalid(keep) == keep


def test_encoded_secret_refused_subject_action_scope():
    for value in SECRET_ENC:
        assert a.subject_or_none(value) is None
        assert a.action_or_none(value) is None
        assert a.text_or_empty(value) == ""
        assert a.scope_is_valid({
            "space_id": "s1", "agent_id": "bot1",
            "kind": value}) is False
    assert a.subject_or_none("fish & chips") == "fish & chips"
    assert a.subject_or_none("100% coverage") == "100% coverage"


def test_decision_encoded_secret_and_unsafe_int_refused():
    assert a.decision_extra_or_none(
        {"cmd": "echo %73k-1234567890abcdefghij"}) is None
    assert a.decision_extra_or_none(
        {"cmd": "echo sk\u20101234567890abcdefghij"}) is None
    assert a.decision_extra_or_none(
        {"count": 9007199254740993}) is None
    assert a.decision_extra_or_none(
        {"x": {"y": 9007199254740993}}) is None
    assert a.decision_extra_or_none(
        {"count": 9007199254740991}) == {"count": 9007199254740991}
    assert a.decision_extra_or_none(
        {"normal": "hello"}) == {"normal": "hello"}


def test_rule_targets_garbage_prefix_collects_true():
    rule = a.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "fp1",
        "targets": [""] * 100 + ["/tmp/real", "alice&ampbob"]})
    assert rule["targets"] == ["/tmp/real"]
