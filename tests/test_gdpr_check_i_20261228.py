"""GDPR residual guards (gdpr-check-i 20261228): QP/variant
stock identity and scope, injection-separator identity,
leet/synonym/QP secrets, details shadow/sensitive keys,
filler body text."""
import pytest

from src.common.compliance_value import (
    compliance_category_key, compliance_details,
    compliance_exact_enum, compliance_exact_id,
    compliance_exact_scope_list, compliance_exact_text_dict,
    compliance_exact_text_or_none, compliance_identity_or_none,
    compliance_priority, compliance_risk_level, compliance_scope_key,
    compliance_stored_identity_key)
from src.compliance.gdpr import (
    ConsentStatus, DataBreachManager, DataSubjectRight,
    DataSubjectRightsManager)


def test_qp_variant_stock_erased_and_qp_words_true():
    for stock in ("=61lice", "agent=3aalice", "=61gent:alice",
                  "agent∶alice", "agent／alice"):
        assert compliance_stored_identity_key(stock) == "alice"
        m = DataSubjectRightsManager()
        m._user_data[stock] = {"profile": {"name": "Alice"}}
        assert m.get_data_for_access("alice")["data"] == {
            "profile": {"name": "Alice"}}
        assert m.erase_data("alice") == {"profile": 1}
        assert m._user_data[stock] == {}
    assert compliance_scope_key("=70rofile") == "profile"
    assert compliance_category_key("=70rofile") == "profile"
    assert compliance_exact_scope_list(
        ["profile", "=70rofile"]) == ["profile"]
    m = DataSubjectRightsManager()
    m._user_data["alice"] = {"=70rofile": {"x": 1},
                             "other": {"y": 2}}
    assert m.erase_data("alice", scope=["profile"]) == {
        "profile": 1}
    assert m._user_data["alice"] == {"other": {"y": 2}}
    for word in ("=68igh", "h=69gh"):
        assert compliance_risk_level(word) == "high"
    assert compliance_priority("critica=6c") == "critical"
    assert compliance_exact_enum(
        "withdr=61wn", ConsentStatus) is ConsentStatus.WITHDRAWN
    b = DataBreachManager()
    rec = b.record_breach("leak", "desc")
    rec.risk_level = "=68igh"
    assert rec.breach_id in [
        r.breach_id for r in b.get_pending_notifications()]


def test_injection_separator_identity_refused():
    for bad in ("alice;bob", "alice,bob", "alice#bob",
                "alice?bob"):
        assert compliance_identity_or_none(bad) is None
        assert compliance_exact_id(bad) is None
    m = DataSubjectRightsManager()
    with pytest.raises(ValueError):
        m.register_user_data("alice;bob", {"profile": {"x": 1}})
    with pytest.raises(ValueError):
        m.submit_request("alice;bob", DataSubjectRight.ERASURE)
    for good in ("alice", "Smith, John", "alice@example.com",
                 "alice+bob@example.com", "AT&T", "a=b",
                 "café", "alice bob", "llama3:8b"):
        assert compliance_identity_or_none(good) is not None


def test_leet_synonym_qp_secret_refused():
    for secret in ("p@ssword hunter2value",
                   "reset_code=ABC123456",
                   "reset_code ABC123456",
                   "magic_link abcdefgh12",
                   "=73k-" + "A" * 16,
                   "s3cret value12345",
                   "t0ken abcdefgh12"):
        assert compliance_exact_text_or_none(
            "note " + secret + " end") is None
        assert compliance_details({"k": "note " + secret}) == {}
    assert compliance_exact_text_or_none(
        "password manager, token count is 3, docs/guide: intro, "
        "rock & roll, 100% coverage, gpt-4.1") is not None
    assert compliance_details({"k": "gpt-4.1 notes"}) == {
        "k": "gpt-4.1 notes"}


def test_details_textdict_sensitive_shadow_keys():
    for key in ("p@ssword", "reset_code", "s3cret",
                "[password]", "my password", "token∶"):
        assert compliance_details({key: "hunter2"}) == {}
        assert compliance_details({"a": {key: "hunter2"}}) == {
            "a": {}}
        assert compliance_exact_text_dict({key: "hunter2"}) is None
    for dup in ({"name": "a", "n&#97;me": "b"},
                {"name": "a", "n=61me": "b"},
                {"name": "a", "[name]": "b"},
                {"name": "a", "name=20": "b"}):
        with pytest.raises(ValueError):
            compliance_details(dup)
        assert compliance_exact_text_dict(dup) is None
    assert compliance_details({"token_count": 3}) == {
        "token_count": 3}
    assert compliance_exact_text_dict(
        {"token_count": "3", "author": "alice"}) == {
        "token_count": "3", "author": "alice"}


def test_filler_body_text_refused():
    for filler in ("\u17b4", "\u3164", "\u2800", "\ufffc"):
        assert compliance_exact_text_or_none(
            "note " + filler + " end") is None
        with pytest.raises(ValueError):
            compliance_details({"k": "note " + filler})
    assert compliance_exact_text_or_none(
        "café notes 💻 done") is not None
