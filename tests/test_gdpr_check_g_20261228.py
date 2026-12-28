"""GDPR residual guards (gdpr-check-g 20261228): wrapped/edge
second identity, encoded risk words, punctuation/encoded split
secrets, garbage-prefix hiding, shadow-duplicate text dict."""
import pytest

from src.common.compliance_value import (
    compliance_details, compliance_exact_enum_list,
    compliance_exact_id, compliance_exact_scope_list,
    compliance_exact_str_list, compliance_exact_text_dict,
    compliance_exact_text_or_none, compliance_identity_or_none,
    compliance_priority, compliance_risk_level,
    compliance_scope_key, compliance_stored_identity_key,
    exact_store_values)
from src.compliance.gdpr import (
    ConsentStatus, DataBreachManager, DataSubjectRight,
    DataSubjectRightsManager)

SPLIT_SECRETS = (
    "s,k-" + "A" * 16, "s(k-" + "A" * 16, "s#k-" + "A" * 16,
    "s[k-" + "A" * 16, "s&k-" + "A" * 16,
    "&#115;k-" + "A" * 16, "%73k-" + "A" * 16,
    "\\u0073k-" + "A" * 16)


def test_wrapped_edge_identity_refused_legacy_erased():
    for bad in ("(alice)", "[alice]", ".alice", "-alice",
                "alice,", "alice!", "a..b", "alice::bob",
                "_alice", "alice-"):
        assert compliance_identity_or_none(bad) is None
        assert compliance_exact_id(bad) is None
    for good in ("alice", "alice@example.com", "café", "中文用户",
                 "alice bob", "llama3:8b", "mary-ann", "o'brien",
                 "A.5.1", "CC6.1"):
        assert compliance_identity_or_none(good) is not None
    assert compliance_exact_id("A.5.1") == "A.5.1"
    m = DataSubjectRightsManager()
    with pytest.raises(ValueError):
        m.register_user_data("(alice)", {"profile": {"x": 1}})
    with pytest.raises(ValueError):
        m.submit_request(".alice", DataSubjectRight.ERASURE)
    # Stock wrapped/entity/edge rows are the same person.
    for stock in ("(alice)", "[alice]", ".alice", "alice,",
                  "&#97;lice", "%61lice", "(agent:alice)"):
        assert compliance_stored_identity_key(stock) == "alice"
        m = DataSubjectRightsManager()
        m._user_data[stock] = {"profile": {"name": "Alice"}}
        assert m.get_data_for_access("alice")["data"] == {
            "profile": {"name": "Alice"}}
        assert m.erase_data("alice") == {"profile": 1}
        assert m._user_data[stock] == {}


def test_encoded_wrapped_risk_reads_true():
    for word in ("h&#105;gh", "%68igh", "(high)", "[high]",
                 ".high", "high,", "\\u0068igh"):
        assert compliance_risk_level(word) == "high"
    assert compliance_priority("(critical)") == "critical"
    assert compliance_priority("%63ritical") == "critical"
    assert compliance_risk_level("banana") is None
    assert compliance_priority("banana") == "medium"
    b = DataBreachManager()
    rec = b.record_breach("leak", "desc")
    assert b.assess_breach(rec.breach_id, "(high)", "bad", ["fix"])
    assert rec.risk_level == "high"
    rec.risk_level = "h&#105;gh"
    assert rec.breach_id in [
        r.breach_id for r in b.get_pending_notifications()]


def test_punctuation_encoded_split_secret_refused():
    for secret in SPLIT_SECRETS:
        assert compliance_exact_text_or_none(
            "note " + secret + " end") is None
        assert compliance_details({"k": "note " + secret}) == {}
        assert secret not in compliance_details({secret: "v"})
    assert compliance_exact_text_or_none(
        "see docs/guide: intro, rock & roll, 100% coverage, "
        "version 1.2.3, gpt-4.1") is not None
    assert compliance_details({"k": "gpt-4.1 notes"}) == {
        "k": "gpt-4.1 notes"}


def test_garbage_prefix_never_hides():
    assert compliance_exact_str_list(
        [""] * 300 + [123] * 300 + ["real"]) == ["real"]
    assert compliance_exact_enum_list(
        ["garbage"] * 300 + ["granted"],
        ConsentStatus) == [ConsentStatus.GRANTED]
    assert compliance_exact_scope_list(
        ["profile"] * 10001 + ["other"])[-1] \
        == "other"

    class Row:
        pass

    store = {f"g{i}": 123 for i in range(10001)}
    row = Row()
    store["real"] = row
    assert exact_store_values(store, Row) == [row]
    # Garbage user keys never hide alice from access/erasure.
    m = DataSubjectRightsManager()
    for i in range(10001):
        m._user_data[f"garbage{i}"] = {"junk": {"x": i}}
    m._user_data["alice"] = {"profile": {"name": "Alice"}}
    assert m.get_data_for_access("alice")["data"] == {
        "profile": {"name": "Alice"}}
    assert m.erase_data("alice") == {"profile": 1}


def test_scope_shadow_category_and_text_dict_dup():
    assert compliance_scope_key("(profile)") == "profile"
    assert compliance_scope_key(".profile") == "profile"
    assert compliance_scope_key("&#112;rofile") == "profile"
    assert compliance_scope_key("profile") == "profile"
    m = DataSubjectRightsManager()
    m._user_data["alice"] = {"(profile)": {"x": 1},
                             "other": {"y": 2}}
    assert m.erase_data("alice", scope=["profile"]) == {
        "profile": 1}
    assert m._user_data["alice"] == {"other": {"y": 2}}
    assert compliance_exact_text_dict(
        {"name": "a", "Name": "b"}) is None
    assert compliance_exact_text_dict(
        {"name": "a", "ｎａｍｅ": "b"}) is None
    assert compliance_exact_text_dict({"name": "a"}) == {"name": "a"}
