"""compliance-check-d 20261228 guards: residual shadow shapes.

Probe-proven (temp dir only): Windows-alias data-subject
identities rode beside the bare identity, homoglyph risk/
priority words read garbage hiding a pending duty, shadow
enum spellings read unanswered, year-9999 evidence epochs
presented, details shadow-duplicate/reserved/enclosing keys
double-presented, and a stock enclosing-mark namespace row
never resolved for erasure.  Judgement stays in the sole
authority src/common/compliance_value.py.
"""
from enum import Enum

import pytest

from src.common.compliance_value import (
    compliance_details,
    compliance_exact_enum,
    compliance_exact_epoch,
    compliance_exact_text_or_none,
    compliance_identity_or_none,
    compliance_priority,
    compliance_risk_level,
    compliance_stored_identity_key,
)


class _Status(Enum):
    IMPLEMENTED = "implemented"
    OPEN = "open"


def test_identity_windows_alias_refused():
    for bad in ("CON", "con.txt", "nul", "COM1", "alice.",
                "CON:ads", "a/b", "../alice"):
        assert compliance_identity_or_none(bad) is None, bad
    for good in ("alice@example.com", "Alice Smith", "café",
                 "中文名", "alice-1", "llama3:8b"):
        assert compliance_identity_or_none(good) == good, good


def test_shadow_risk_and_priority_read_true():
    assert compliance_risk_level("hіgh") == "high"
    assert compliance_priority("critіcal") == "critical"
    assert compliance_risk_level("high") == "high"
    assert compliance_risk_level("banana") is None


def test_shadow_enum_reads_true_member():
    assert compliance_exact_enum(
        "ｉｍｐｌｅｍｅｎｔｅｄ", _Status) is _Status.IMPLEMENTED
    assert compliance_exact_enum(
        "imple\u200bmented", _Status) is _Status.IMPLEMENTED
    assert compliance_exact_enum(
        "IMPLEMENTED", _Status) is _Status.IMPLEMENTED
    assert compliance_exact_enum("banana", _Status) is None


def test_epoch_beyond_2100_refused():
    assert compliance_exact_epoch(253402300799) is None
    assert compliance_exact_epoch(4133980800) is None
    assert compliance_exact_epoch(4102444800) == 4102444800.0
    assert compliance_exact_epoch(1700000000) == 1700000000.0


def test_details_shadow_keys_refused():
    with pytest.raises(ValueError):
        compliance_details({"name": "a", "ｎａｍｅ": "b"})
    with pytest.raises(ValueError):
        compliance_details({"name": "a", "nаme": "b"})
    with pytest.raises(ValueError):
        compliance_details({"null": "x"})
    with pytest.raises(ValueError):
        compliance_details({"key\u20d0": "v"})
    with pytest.raises(ValueError):
        compliance_details({"\ue000key": "v"})
    assert compliance_details({"note": "café 中文"}) == {
        "note": "café 中文"}


def test_body_text_enclosing_private_refused():
    assert compliance_exact_text_or_none(
        "evidence note\u20d0 here please", cap=10000) is None
    assert compliance_exact_text_or_none(
        "evidence \ue000 note here", cap=10000) is None
    assert compliance_exact_text_or_none(
        "evidence café note here", cap=10000) == \
        "evidence café note here"


def test_stored_namespace_enclosing_resolves():
    assert compliance_stored_identity_key(
        "agent\u20d0:alice") == "alice"
    assert compliance_stored_identity_key("agent:alice") == "alice"
    assert compliance_stored_identity_key("alice") == "alice"
