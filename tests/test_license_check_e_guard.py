"""License-check-e 20261227 guard: residual shadow/evil shapes.

Probe-proven: fullwidth/homoglyph/combining spellings of AGPL,
Commons-Clause and CC-BY-NC read warn (not block) and split
registry/SBOM identities; space/combining-split secrets rode
exact_text; revocation shadow ids never matched the judged
nonce/licensee; evil str-subclass dict keys crashed every
judged entry point through hash/eq hooks.
"""
from __future__ import annotations

import pytest

from src.common import license_value as lv


class _Evil(str):
    # Eq hook claims every lookup: a stored evil key reads as
    # whichever judged key the gate asks for.
    def __hash__(self):
        return str.__hash__(self)

    def __eq__(self, other):
        return True


def test_shadow_license_spellings_classify_as_themselves():
    for expr in ("ＡＧＰＬ-3.0", "АGPL-3.0", "AGPĹ-3.0",
                 "MIT AND ＡＧＰＬ", "Commonś-Clause",
                 "ＣＣ-ＢＹ-ＮＣ-4.0", "ＢＵＳＬ-1.1"):
        assert lv.classify_scancode_expression(expr) == "block", expr
    assert lv.license_family("ＭＩＴ") == "mit"
    assert lv.license_family("ＡＧＰＬ-3.0") == "agpl"
    assert lv.lic_compatible("MIT", "ＭＩＴ") is True
    assert lv.lic_compatible("MIT", "MIT AND ＡＧＰＬ") is False
    assert lv.classify_scancode_expression("ＭＩＴ") == "ok"
    assert lv.classify_scancode_expression("café License") == "warn"


def test_shadow_identities_do_not_split():
    assert lv.norm_name("Ｆｏｏ") == lv.norm_name("Foo")
    assert lv.norm_name("Fоo") == "foo"
    with pytest.raises(ValueError):
        lv.judged_registry({
            "allow_licenses": ["ＭＩＴ"],
            "restricted_licenses": ["MIT"],
            "components": [{"name": "x", "license": "MIT"}]})
    with pytest.raises(ValueError):
        lv.judged_sbom_components({"components": [
            {"name": "Foo", "version": "1"},
            {"name": "Ｆｏｏ", "version": "2"}]})
    judged = lv.judged_allowlist([{
        "path": "a.py", "license": "ＡＧＰＬ-3.0", "reason": "x"}])
    assert judged[0]["path"] == "a.py"
    drift = lv.judged_inventory_drift(
        {"items": [{"name": "foo", "version": "1",
                    "license": "ＭＩＴ", "registered": True}],
         "unregistered": [], "count": 1},
        {"foo": "1"}, {"foo": {"license": "MIT"}})
    assert drift == []


def test_split_secret_rejected():
    token = "abcdefghijklmnopqrstuvwxyz0123456789"
    assert lv.exact_text(f"sk- {token}") is None
    assert lv.exact_text(f"sk- {token}") is None
    assert lv.exact_text(f"sk-́{token}") is None
    assert lv.exact_text("café") is not None


def test_revocation_shadow_ids_match():
    assert "abc-123" in lv.judged_revocations({"revoked": ["ａｂｃ-123"]})
    assert lv.revocation_match(
        "ｎｏｎｃｅ", "ａｂｃ-123",
        lv.judged_revocations({"revoked": ["abc-123"]}))
    assert "abc-123" in lv.judged_revoked_set({"ａｂｃ-123"})
    assert lv.revocation_match(
        "abc-123", "x", lv.judged_revoked_set({"ａｂｃ-123"}))


def test_evil_keys_do_not_crash_or_ride():
    with pytest.raises(ValueError):
        lv.judged_registry({_Evil("allow_licenses"): []})
    with pytest.raises(ValueError):
        lv.judged_sbom_components({_Evil("components"): []})
    with pytest.raises(ValueError):
        lv.judged_scancode_findings({_Evil("files"): []})
    assert lv.judged_licence_payload({_Evil("licensee"): "x"}) is None
    assert lv.judged_inventory_drift(
        {"items": []}, {_Evil("foo"): "1"})
    # Canonical duplicate keys are one key, never two readings.
    with pytest.raises(ValueError):
        lv.judged_registry({
            "allow_licenses": ["MIT"], "ａｌｌｏｗ_licenses": ["AGPL"],
            "restricted_licenses": [],
            "components": [{"name": "x", "license": "MIT"}]})
    payload = {"licensee": "x", "edition": "pro",
               "issued_at": "2026-01-01", "features": ["a", "ａ"],
               "nonce": "n1", "signature": "aaaa"}
    for _kw in ({}, {"allow_expired_before_issue": True}):
        assert lv.judged_licence_payload(payload, **_kw) is None
