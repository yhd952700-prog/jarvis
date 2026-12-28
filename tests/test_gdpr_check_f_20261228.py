"""GDPR residual guards (gdpr-check-f 20261228): namespace second
identity, Windows-alias ids, fullwidth/enclosing risk words,
separator-split secrets in body/details."""
import pytest

from src.common.compliance_value import (
    compliance_details, compliance_exact_id,
    compliance_exact_text_or_none, compliance_identity_or_none,
    compliance_priority, compliance_risk_level)
from src.compliance.gdpr import (
    DataBreachManager, DataSubjectRight, DataSubjectRightsManager)

SPLIT_SECRETS = (
    "sk/-" + "A" * 16, "s.k-" + "A" * 16, "sk·-" + "A" * 16,
    "ghp/." + "A" * 16, "sk_-" + "A" * 16)


def test_namespace_identity_refused_legacy_erased():
    for bad in ("agent:alice", "bot:alice", "space:alice",
                "owner:alice", "system:alice", "human/alice",
                "human|alice", "ａｇｅｎｔ：alice"):
        assert compliance_identity_or_none(bad) is None
    for good in ("alice", "alice@example.com", "café", "中文用户",
                 "alice bob", "llama3:8b"):
        assert compliance_identity_or_none(good) is not None
    m = DataSubjectRightsManager()
    with pytest.raises(ValueError):
        m.register_user_data("agent:alice", {"profile": {"x": 1}})
    with pytest.raises(ValueError):
        m.submit_request("human/alice", DataSubjectRight.ERASURE)
    # Stock namespace row is the same person: access sees it and
    # erasure removes it instead of leaving personal data behind.
    m._user_data["agent:alice"] = {"profile": {"name": "Alice"}}
    assert m.get_data_for_access("alice")["data"] == {
        "profile": {"name": "Alice"}}
    assert m.erase_data("alice") == {"profile": 1}
    assert m.get_data_for_access("alice")["data"] == {}


def test_alias_and_path_ids_refused():
    for bad in ("CON", "con.txt", "nul", "COM1", "alice.",
                "alice:ads", "a/b", "a\\b", "../alice",
                "agent:alice"):
        assert compliance_exact_id(bad) is None
    for good in ("550e8400-e29b-41d4-a716-446655440000", "A.5.1",
                 "CC6.1", "data_minimization", "pending", "café"):
        assert compliance_exact_id(good) == good


def test_shadow_risk_and_priority_read_true():
    assert compliance_risk_level("ｈｉｇｈ") == "high"
    assert compliance_risk_level("high\u20d0") == "high"
    assert compliance_priority("ｃｒｉｔｉｃａｌ") == "critical"
    assert compliance_risk_level("banana") is None
    b = DataBreachManager()
    rec = b.record_breach("leak", "desc")
    assert b.assess_breach(rec.breach_id, "ｈｉｇｈ", "bad", ["fix"])
    assert rec.risk_level == "high"
    rec.risk_level = "ｈｉｇｈ"
    assert rec.breach_id in [
        r.breach_id for r in b.get_pending_notifications()]


def test_separator_split_secret_refused():
    for secret in SPLIT_SECRETS:
        assert compliance_exact_text_or_none(
            "note " + secret + " end") is None
        assert compliance_details({"k": "note " + secret}) == {}
        assert compliance_details({secret: "v"}) == {} or \
            secret not in compliance_details({secret: "v"})
    # Legitimate separator text keeps.
    assert compliance_exact_text_or_none(
        "see docs/guide: intro, version 1.2.3") is not None
    assert compliance_details({"k": "gpt-4.1 notes"}) == {
        "k": "gpt-4.1 notes"}
