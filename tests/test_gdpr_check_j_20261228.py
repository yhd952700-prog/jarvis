"""GDPR residual guards (gdpr-check-j 20261228): case stock
identity/category, overlay/variant stock identity/category,
variant-separator shadow vocab, lone shadow details keys."""
import pytest

from src.common.compliance_value import (
    compliance_category_key, compliance_details,
    compliance_exact_enum, compliance_exact_scope_list,
    compliance_exact_text_dict, compliance_priority,
    compliance_risk_level, compliance_scope_key,
    compliance_stored_identity_key)
from src.compliance.gdpr import (
    ConsentStatus, DataBreachManager, DataSubjectRightsManager)


def test_case_stock_identity_and_category_erased():
    for stock in ("Alice", "ALICE", "aLiCe"):
        assert compliance_stored_identity_key(stock) == "alice"
        m = DataSubjectRightsManager()
        m._user_data[stock] = {"profile": {"name": "Alice"}}
        assert m.get_data_for_access("alice")["data"] == {
            "profile": {"name": "Alice"}}
        assert m.erase_data("alice") == {"profile": 1}
        assert m._user_data[stock] == {}
    # Registered-case uid still reaches the bare stock row.
    m = DataSubjectRightsManager()
    m._user_data["alice"] = {"profile": {"x": 1}}
    assert m.erase_data("Alice") == {"profile": 1}
    assert compliance_scope_key("Profile") == "profile"
    assert compliance_category_key("PROFILE") == "profile"
    assert compliance_exact_scope_list(
        ["Profile", "profile", "PROFILE"]) == ["profile"]
    m = DataSubjectRightsManager()
    m._user_data["alice"] = {"Profile": {"x": 1},
                             "other": {"y": 2}}
    assert m.erase_data("alice", scope=["profile"]) == {
        "profile": 1}
    assert m._user_data["alice"] == {"other": {"y": 2}}


def test_overlay_variant_stock_identity_and_category():
    for stock, bare in (("a\u0336lice", "alice"),
                        ("alice\u2022bob", "alice.bob"),
                        ("alice\u2044bob", "alice.bob")):
        assert compliance_stored_identity_key(stock) == bare
        m = DataSubjectRightsManager()
        m._user_data[stock] = {"profile": {"x": 1}}
        assert m.get_data_for_access(bare)["data"] == {
            "profile": {"x": 1}}
        assert m.erase_data(bare) == {"profile": 1}
        assert m._user_data[stock] == {}
    assert compliance_scope_key("p\u0336rofile") == "profile"
    assert compliance_category_key("p\u0336rofile") == "profile"
    m = DataSubjectRightsManager()
    m._user_data["alice"] = {"p\u0336rofile": {"x": 1},
                             "other": {"y": 2}}
    assert m.erase_data("alice", scope=["profile"]) == {
        "profile": 1}
    assert m._user_data["alice"] == {"other": {"y": 2}}
    # Accent identity keeps its spelling (no accent merging).
    assert compliance_stored_identity_key("café") == "café"


def test_variant_separator_shadow_vocab_true():
    for word in ("h\u2022igh", "h\u2044igh", "h\u29f8igh"):
        assert compliance_risk_level(word) == "high"
        assert compliance_priority(word) == "high"
    assert compliance_priority("crit\u2022ical") == "critical"
    assert compliance_exact_enum(
        "with\u2022drawn", ConsentStatus) is ConsentStatus.WITHDRAWN
    b = DataBreachManager()
    rec = b.record_breach("leak", "desc")
    rec.risk_level = "h\u2022igh"
    assert rec.breach_id in [
        r.breach_id for r in b.get_pending_notifications()]
    assert compliance_risk_level("banana") is None
    assert compliance_priority("banana") == "medium"


def test_lone_shadow_details_keys_refused():
    for key in ("[name]", "name\u2022", "«name»", "(name)",
                "name。"):
        with pytest.raises(ValueError):
            compliance_details({key: "a"})
        with pytest.raises(ValueError):
            compliance_details({"a": {key: "a"}})
        assert compliance_exact_text_dict({key: "a"}) is None
    assert compliance_details(
        {"name": "a", "my-key": "b", "café": "c",
         "token_count": 3}) == {
        "name": "a", "my-key": "b", "café": "c",
        "token_count": 3}
    assert compliance_exact_text_dict(
        {"name": "a", "author": "alice"}) == {
        "name": "a", "author": "alice"}
