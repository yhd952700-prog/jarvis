"""approval-check-o: PII text, wrapped/leet vocab, overlay
identity, leet shadow keys, garbage-prefix rule targets."""
import time

from src.common import approval_value as a

PII = "身份证号: 110101199001011234"
PHONE = "手机号: 13800138000"


def test_pii_text_faces_refused():
    assert a.subject_or_none(f"pay {PII}") is None
    assert a.action_or_none(f"do {PHONE}") is None
    assert a.targets_or_none([PII]) is None
    assert a.clean_stored_subject(PII) == ""
    assert a.clean_stored_action(PHONE) == ""
    assert a.presentation_text_or_empty(PHONE) == ""
    assert a.decision_extra_or_none({"note": PII}) is None
    assert a.scope_is_valid({
        "space_id": "sp1", "agent_id": "alice",
        "kind": PII}) is False
    rule = a.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "fp1", "title": PII})
    assert rule["title"] == ""
    # Prose / identity keeps.
    assert a.subject_or_none("password manager review")
    assert a.subject_or_none("token count is 3")
    assert a.identity_or_invalid("alice") == "alice"


def test_wrapped_leet_vocab_reads_true_word():
    assert a.status_or_none("[rejected]") == "rejected"
    assert a.status_or_none("approved。") == "approved"
    assert a.status_or_none("appr0ved") == "approved"
    assert a.status_or_none("«pending»") == "pending"
    assert a.risk_level_or_none("[HIGH]") == "HIGH"
    assert a.risk_level_or_none("h1gh") == "HIGH"
    assert a.risk_level_or_none("cr1tical。") == "CRITICAL"
    assert a.workflow_status_or_empty("[executed]") == "executed"
    assert a.workflow_status_or_empty("ex3cuted") == "executed"
    assert a.workflow_status_or_empty("expired。") == "expired"
    assert a.status_or_none("appr0vedx") is None
    assert a.risk_level_or_none("h1ghx") is None
    assert a.workflow_status_or_empty("[bogus]") == ""


def test_overlay_and_trailing_variant_identity_refused():
    for bad in ("a\u0336lice", "alice\u2022", "alice\u00b7"):
        assert a.identity_or_invalid(bad) == a.INVALID_IDENTITY
        assert a.space_id_or_none(bad) is None
        assert a.approval_id_or_none(bad) is None
        assert a.exact_token_or_empty(bad) == ""
    for good in ("mary-ann", "alice.bob", "café", "AT&T"):
        assert a.identity_or_invalid(good) == good


def test_leet_shadow_and_reserved_keys_refused():
    now = time.time()
    binding = {
        "session_id": "s1", "space_id": "sp1", "bot_key": "b1",
        "kind": "desktop", "fingerprint": "fp1",
        "expires_at": now + 3600, "consumed": False,
        "c0nsumed": True}
    assert a.binding_record_or_none(binding) is None
    assert a.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "fp1",
        "amount_cap": 5, "am0unt_cap": 999}) is None
    assert a.scope_is_valid({
        "space_id": "sp1", "agent_id": "alice",
        "spac3_id": "evil"}) is False
    assert a.decision_extra_or_none({"t1tle": "x"}) is None
    assert a.decision_extra_or_none({"operat10n": "x"}) is None
    assert a.decision_extra_or_none(
        {"count": 1, "c0unt": 2}) is None
    assert a.decision_extra_or_none({"cmd": "ls"}) == {"cmd": "ls"}


def test_rule_targets_garbage_prefix_keeps_true():
    rule = a.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "fp1",
        "targets": [""] * 10001 + ["/tmp/true"]})
    assert rule["targets"] == ["/tmp/true"]
    rule = a.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "fp1",
        "targets": [None] * 10001 + ["/tmp/true"]})
    assert rule["targets"] == ["/tmp/true"]
