"""GDPR residual guards (gdpr-check-d 20261227): shadow identity,
noncharacters, split secrets, garbage caps, risk shadow words."""
import time

from src.common.compliance_value import (
    compliance_count, compliance_details, compliance_exact_rows,
    compliance_exact_store_rows, compliance_exact_str_list,
    compliance_exact_text_dict, compliance_exact_text_or_none,
    compliance_limit, compliance_priority, compliance_risk_level,
    exact_store_values)
from src.compliance.gdpr import (
    ConsentManager, DataBreachManager, DataCategory,
    DataSubjectRightsManager, ProcessingActivityType,
    ProcessingRecordsManager)

SECRET = "sk-" + "a" * 40


def test_shadow_and_invisible_identity():
    # NFD/NFC and NBSP/multi-space spellings are one identity.
    assert compliance_exact_text_or_none("cafe\u0301", cap=256) == "café"
    assert compliance_exact_text_or_none("a\u00a0b", cap=256) == "a b"
    assert compliance_exact_text_or_none("a  b", cap=256) == "a b"
    # Noncharacters / CGJ / variation selectors / pure marks never
    # ride an identity; a ZWNJ name stays legitimate.
    for bad in ("user\ufdd0x", "user\ufffex", "user\u034fx",
                "user\ufe0fx", "\u0301\u0301"):
        assert compliance_exact_text_or_none(bad, cap=256) is None
    assert compliance_exact_text_or_none(
        "می\u200cخواهم", cap=256) is not None
    # Body text keeps an emoji variation selector but refuses
    # CGJ / noncharacters / pure marks.
    assert compliance_exact_text_or_none("done ❤️") is not None
    assert compliance_exact_text_or_none("note\u034fhere") is None
    assert compliance_exact_text_or_none("note\ufdd0here") is None
    # A secret split by a space still reads secret, identity
    # and body alike.
    assert compliance_exact_text_or_none(
        "sk- " + "a" * 40, cap=256) is None
    assert compliance_exact_text_or_none(
        "note sk- " + "a" * 40 + " end") is None
    # Shadow duplicates dedupe / refuse instead of double-presenting.
    assert compliance_exact_str_list(
        ["cafe\u0301", "café", "a\u00a0b", "a b"]) == ["café", "a b"]
    assert compliance_exact_text_dict(
        {"a": "x", "a ": "y"}) is None
    assert compliance_exact_text_dict(
        {"cafe\u0301": "x", "café": "y"}) is None


def test_garbage_caps_and_defaults():
    assert compliance_exact_text_or_none("hello", cap="x") is None
    assert compliance_exact_text_or_none("hello", cap=10 ** 9) is None
    assert compliance_exact_text_or_none("hello", cap=-1) is None
    assert compliance_limit("x", default=10 ** 30) == 10000
    assert compliance_count("x", default=-5) == 0
    assert compliance_count("x", default=10 ** 30) == 10_000_000
    assert exact_store_values({}, object, cap=-1) == []
    assert exact_store_values({}, object, cap="x") == []
    assert compliance_exact_rows([1, 2], int, cap=-1) == [1, 2]
    assert compliance_exact_store_rows({}, object, "id", cap="x") == []


def test_erasure_shadow_identity():
    m = DataSubjectRightsManager()
    m.register_user_data("cafe\u0301", {"profile": {"name": "x"}})
    # Access and erasure under the NFC spelling reach NFD data:
    # a shadow spelling must never leave personal data behind.
    assert m.get_data_for_access("café")["data_categories"] == ["profile"]
    assert m.erase_data("café") == {"profile": 1}
    assert m.get_data_for_access("cafe\u0301")["data_categories"] == []
    # Stock shadow rows (stored before canonical judgement) too.
    m._user_data["cafe\u0301"] = {"cafe\u0301": [1, 2], "keep": [3]}
    assert m.erase_data("café", scope=["café"]) == {"café": 2}
    assert m.get_data_for_access("café")["data_categories"] == ["keep"]


def test_risk_shadow_words():
    assert compliance_risk_level("HIGH") == "high"
    assert compliance_risk_level("high\u00a0") == "high"
    assert compliance_risk_level("high\u200b") == "high"
    assert compliance_risk_level("banana") is None
    assert compliance_priority(" Critical\u00a0") == "critical"
    assert compliance_priority("banana") == "medium"
    # A tampered shadow risk level never hides a pending duty.
    b = DataBreachManager()
    br = b.record_breach("leak")
    br.risk_level = "HIGH"
    assert br in b.get_pending_notifications()
    assert b.assess_breach(br.breach_id, "High", "bad", []) is True
    assert br.risk_level == "high"


def test_future_consent_and_processing():
    c = ConsentManager()
    c.grant_consent("u", "marketing")
    c._consents["u"][0].granted_at = time.time() + 80000
    assert c.has_consent("u", "marketing") is False
    assert c.get_active_consents("u") == []
    p = ProcessingRecordsManager()
    r = p.add_record("ctrl", ProcessingActivityType.COLLECTION,
                     [DataCategory.CONTACT], ["users"], ["ops"])
    r.started_at = time.time() + 10 * 365 * 86400
    report = p.generate_article30_report()
    assert report["active_records"] == 0
    assert report["records"] == []


def test_details_bounded_and_clean():
    import pytest
    with pytest.raises(ValueError):
        compliance_details({f"k{i}": "x" * 100000 for i in range(50)})
    with pytest.raises(ValueError):
        compliance_details({"a": 1e308})
    with pytest.raises(ValueError):
        compliance_details({"b\ufdd0": "v"})
    # Split secrets strip like exact secrets (details contract).
    assert compliance_details(
        {"a": "note sk- " + "a" * 40, "ok": "fine"}) == {"ok": "fine"}
    assert compliance_details({"c": -0.0}) == {"c": 0.0}
    assert str(compliance_details({"c": -0.0})["c"]) == "0.0"
