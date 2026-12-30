"""GDPR residual guards (gdpr-check-d 20261227): shadow identity,
noncharacters, split secrets, garbage caps, risk shadow words."""
import time

from src.common.compliance_value import (
    compliance_count, compliance_details, compliance_exact_rows,
    compliance_exact_store_rows, compliance_exact_str_list,
    compliance_exact_text_dict, compliance_exact_text_or_none,
    compliance_limit, compliance_priority, compliance_risk_level,
    exact_store_values)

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
