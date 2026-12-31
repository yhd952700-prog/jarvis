"""approval-check-p: non-ASCII namespace / leet reserved
identity, bare email refused, hyphen-labelled PII/synonym
values, nested decision sensitive keys, namespace shadow
scope keys."""
import time

from src.common import approval_value as a

EMAIL = "alice@example.com"


def test_nonascii_namespace_and_leet_reserved_refused():
    for bad in ("human\u5bc6alice", "role\U0001f600alice",
                "nu11", "n0ne", "undef1ned", "gl0bal_legacy"):
        assert a.identity_or_invalid(bad) == a.INVALID_IDENTITY
        assert a.space_id_or_none(bad) is None
        assert a.approval_id_or_none(bad) is None
        assert a.exact_token_or_empty(bad) == ""
    for good in ("alice\u5bc6bob", "mary-ann", "alice.bob",
                 "café", "AT&T"):
        assert a.identity_or_invalid(good) == good


def test_bare_email_identity_kept_labelled_refused():
    assert a.identity_or_invalid(EMAIL) == EMAIL
    assert a.space_id_or_none(EMAIL) == EMAIL
    assert a.subject_or_none(EMAIL) == EMAIL
    assert a.targets_or_none([EMAIL]) == [EMAIL]
    assert a.decision_extra_or_none(
        {"author": EMAIL}) == {"author": EMAIL}
    rule = a.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "fp1",
        "created_by": EMAIL})
    assert rule["created_by"] == EMAIL
    assert a.subject_or_none(f"email: {EMAIL}") is None


def test_hyphen_labelled_values_refused():
    for bad in ("身份证号-110101199001011234",
                "magic_link-abc123xyz", "invite_code-abc123",
                "取件码-123456", "credit-score-750",
                "passw0rd", "s3cret", "t0ken"):
        assert a.subject_or_none(bad) is None, bad
        assert a.identity_or_invalid(bad) == a.INVALID_IDENTITY
        assert a.targets_or_none([bad]) is None
    assert a.decision_extra_or_none(
        {"note": "身份证号-110101199001011234"}) is None
    # Bare topic / prose keeps.
    assert a.subject_or_none("password manager review")
    assert a.subject_or_none("password-manager review")
    assert a.subject_or_none("credit score explained")
    assert a.subject_or_none("token count is 3")
    assert a.identity_or_invalid("token_count") == "token_count"
    assert a.identity_or_invalid("author") == "author"


def test_decision_nested_sensitive_keys_refused():
    for bad in ({"x": {"magic_link": "v123"}},
                {"x": {"invite_code": "v123"}},
                {"x": {"reset_code": "v123"}},
                {"x": {"passw0rd": "v123"}},
                {"x": [{"s3cret": "v123"}]},
                {"x": {"voter_id": "v123"}},
                {"x": {"credit_score": 750}}):
        assert a.decision_extra_or_none(bad) is None, bad
    assert a.decision_extra_or_none(
        {"cmd": "ls", "author": "alice",
         "token_count": 3}) == {
             "cmd": "ls", "author": "alice", "token_count": 3}


def test_scope_namespace_shadow_keys_refused():
    for key in ("human\u5bc6space_id", "human:space_id",
                "role:agent_id", "agent\u5bc6space_id"):
        assert a.scope_is_valid({
            "space_id": "sp1", "agent_id": "alice",
            key: "evil"}) is False, key
    now = time.time()
    binding = {
        "session_id": "s1", "space_id": "sp1", "bot_key": "b1",
        "kind": "desktop", "fingerprint": "fp1",
        "expires_at": now + 3600, "consumed": False,
        "human:consumed": True}
    assert a.binding_record_or_none(binding) is None
    assert a.scope_is_valid({
        "space_id": "sp1", "agent_id": "alice",
        "note": "ok"}) is True
