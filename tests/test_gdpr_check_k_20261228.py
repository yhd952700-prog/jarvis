"""GDPR residual guards (gdpr-check-k 20261228): synonym
namespace stock identity, labelled PII identity/text,
PII/bank/pin details keys, labelled category report."""

from src.common.compliance_value import (
    compliance_category_key, compliance_details,
    compliance_exact_id, compliance_exact_text_dict,
    compliance_exact_text_or_none, compliance_identity_or_none,
    compliance_scope_key, compliance_stored_identity_key)
from src.compliance.gdpr import DataSubjectRightsManager

SYNONYMS = ("account", "person", "identity", "contact",
            "operator", "sender", "author", "creator",
            "approver", "reviewer", "manager", "leader",
            "staff", "worker", "guest", "viewer", "assistant")


def test_synonym_namespace_stock_erased_identity_refused():
    for prefix in SYNONYMS:
        stock = f"{prefix}:alice"
        assert compliance_stored_identity_key(stock) == "alice"
        assert compliance_identity_or_none(stock) is None
        m = DataSubjectRightsManager()
        m._user_data[stock] = {"profile": {"x": 1}}
        assert m.get_data_for_access("alice")["data"] == {
            "profile": {"x": 1}}
        assert m.erase_data("alice") == {"profile": 1}
        assert m._user_data[stock] == {}
    # Non-ASCII separator stock rows resolve too.
    for stock in ("human\u5bc6alice", "role\U0001f600alice",
                  "account\uff1aalice"):
        assert compliance_stored_identity_key(stock) == "alice"
        assert compliance_identity_or_none(stock) is None
    assert compliance_identity_or_none("read:docs") == "read:docs"
    assert compliance_identity_or_none("llama3:8b") == "llama3:8b"
    assert compliance_identity_or_none("caf\u00e9") == "caf\u00e9"
    assert compliance_identity_or_none(
        "alice@example.com") == "alice@example.com"


def test_labelled_pii_identity_and_text_refused():
    for bad in ("\u8eab\u4efd\u8bc1\u53f7-110101199001011234",
                "magic_link-abc123xyz",
                "invite_code-abc123xyz",
                "bank_account-123456789",
                "credit-score-750",
                "passw0rd", "s3cret", "t0ken"):
        assert compliance_identity_or_none(bad) is None
        assert compliance_exact_id(bad) is None
        assert compliance_exact_text_or_none(bad, cap=256) is None
        assert compliance_exact_text_or_none(bad) is None
    for bad in ("my pin is 1234", "\u4fe1\u7528\u5206 750"):
        assert compliance_exact_text_or_none(bad) is None
    for keep in ("password manager", "token count is 3",
                 "bank account explained",
                 "credit score explained", "Weekly report",
                 "Maintain a policy that addresses "
                 "information security for all personnel"):
        assert compliance_exact_text_or_none(keep) == keep
    assert compliance_exact_text_or_none(
        "magic_link", cap=256) == "magic_link"
    assert compliance_exact_text_or_none(
        "token_count", cap=256) == "token_count"


def test_pii_bank_pin_details_keys_and_labelled_values():
    details = compliance_details({
        "name": "alice", "author": "alice", "token_count": 3,
        "voter_id": "x", "credit_score": 750,
        "alarm_code": "1234", "bank_account": "123456",
        "pin_code": "1234", "ssh_key": "x",
        "nested": {"voter_id": "x", "note": "ok"},
        "labelled": "magic_link-abc123xyz",
        "prose": "my pin is 1234"})
    assert details["name"] == "alice"
    assert details["author"] == "alice"
    assert details["token_count"] == 3
    for key in ("voter_id", "credit_score", "alarm_code",
                "bank_account", "pin_code", "ssh_key"):
        assert key not in details
    assert details["nested"] == {"note": "ok"}
    assert details.get("labelled") is None
    assert "prose" not in details
    for key in ("voter_id", "credit_score", "bank_account",
                "pin_code"):
        assert compliance_exact_text_dict({key: "x"}) is None
    assert compliance_exact_text_dict(
        {"name": "a", "author": "alice"}) == {
        "name": "a", "author": "alice"}


def test_labelled_category_never_reported_scope_selects():
    bad = "\u8eab\u4efd\u8bc1\u53f7-110101199001011234"
    assert compliance_category_key(bad) is None
    assert compliance_category_key("magic_link-abc123xyz") is None
    # Secret-shaped selectors may still select for erasure.
    assert compliance_scope_key(bad) == bad
    assert compliance_category_key("profile") == "profile"
