"""License-check-d 20261227 guard: residual shadow/unknown shapes.

Probe-proven: CGJ/variation-selector/noncharacter and NFC/NFD or
NBSP spellings split one component into shadow identities that
dodged duplicate checks; an unknown AND term (SomeCustom,
Commons-Clause, EPL, CC-BY-SA) hid behind a permissive neighbour
in lic_compatible and read plain ok in the ScanCode classifier,
weak copyleft (MPL/EPL/CDDL/EUPL/CC-BY-SA/GFDL) was silent, Boost
BSL-1.0 read as Business Source, allow/restricted overlap passed,
allowlist/findings paths accepted Windows alias/traversal shapes,
and a signed licence with garbage/non-ISO expiry dates judged.
"""
from __future__ import annotations

import pytest

from src.common import license_value as lv


def test_exact_text_shadow_spellings_fold_or_reject():
    assert lv.exact_text("react\u034f") is None
    assert lv.exact_text("react\ufe0f") is None
    assert lv.exact_text("react\ufdd0") is None
    assert lv.exact_text("\u0301\u0301") is None
    assert lv.norm_name("cafe\u0301") == lv.norm_name("caf\u00e9")
    assert lv.norm_name("my\u00a0pkg") == "my-pkg"
    with pytest.raises(ValueError):
        lv.judged_registry({
            "allow_licenses": ["MIT"], "restricted_licenses": [],
            "components": [{"name": "caf\u00e9", "license": "MIT"},
                           {"name": "cafe\u0301", "license": "AGPL-3.0"}]})
    with pytest.raises(ValueError):
        lv.judged_sbom_components({"components": [
            {"name": "caf\u00e9", "version": "1"},
            {"name": "cafe\u0301", "version": "2"}]})
    # Legitimate names keep working.
    assert lv.norm_name("highlight.js") == "highlight-js"
    assert lv.exact_text("Apache Software License") is not None


def test_lic_compatible_unknown_and_term_not_masked():
    assert lv.lic_compatible("MIT", "MIT AND SomeCustomLicense") is False
    assert lv.lic_compatible("MIT", "MIT AND Commons-Clause") is False
    assert lv.lic_compatible("MIT", "MIT AND EPL-2.0") is False
    assert lv.lic_compatible("MIT", "MIT AND CC-BY-SA-4.0") is False
    assert lv.lic_compatible(
        "GPL-2.0", "GPL-2.0 WITH SomeCustomException") is False
    # Declared custom licence still matches itself verbatim.
    assert lv.lic_compatible("Tcl/Tk-License", "Tcl/Tk-License") is True
    # Nested choice: taking MIT covers the AND obligation.
    assert lv.lic_compatible(
        "MIT AND MPL-2.0", "(MIT OR Apache-2.0) AND MPL-2.0") is True
    assert lv.lic_compatible("MIT", "MIT License") is True
    assert lv.lic_compatible(
        "LGPL-2.1-or-later",
        "GNU Lesser General Public License v2 or later (LGPLv2+)") is True
    assert lv.lic_compatible(
        "MPL-2.0 AND (Apache-2.0 OR MIT)",
        "MPL-2.0 AND (Apache-2.0 OR MIT)") is True


def test_classify_weak_copyleft_and_unknown_warn():
    for expr in ("MPL-2.0", "EPL-2.0", "CDDL-1.0", "EUPL-1.2",
                 "CC-BY-SA-4.0", "GFDL-1.3", "SomeCustomLicense",
                 "MIT AND SomeCustomLicense", "MIT AND EPL-2.0"):
        assert lv.classify_scancode_expression(expr) == "warn", expr
    for expr in ("MIT", "Apache-2.0", "BSD-3-Clause", "Python-2.0",
                 "BSL-1.0", "MIT OR Apache-2.0"):
        assert lv.classify_scancode_expression(expr) == "ok", expr
    # Business Source shorthand stays block; Boost 1.0 is not it.
    assert lv.classify_scancode_expression("BSL-1.1") == "block"
    assert lv.classify_scancode_expression("BUSL-1.1") == "block"
    assert lv.license_family("BSL-1.0") == "boost"
    assert lv.license_family("MIT AND BSL-1.1") == "bsl"


def test_registry_allow_restricted_overlap_rejected():
    with pytest.raises(ValueError):
        lv.judged_registry({
            "allow_licenses": ["MIT"],
            "restricted_licenses": ["MIT License"],
            "components": [{"name": "a", "license": "MIT"}]})


def test_allowlist_and_findings_path_alias_shapes():
    for path in ("a/CON.txt", "a/file.txt:ads", "a/file.txt.",
                 "../etc/passwd", "/etc/passwd", "a\\b.txt"):
        with pytest.raises(ValueError):
            lv.judged_allowlist([{"path": path, "license": "AGPL-3.0",
                                  "reason": "x"}])
        with pytest.raises(ValueError):
            lv.judged_scancode_findings({"files": [
                {"path": path, "license_expressions": ["MIT"]}]})
    ok = lv.judged_scancode_findings({"files": [
        {"path": "src/caf\u00e9.py", "license_expressions": ["MIT"]}]})
    assert ok[0]["path"] == "src/caf\u00e9.py"


def test_licence_payload_strict_dates():
    base = {"licensee": "Acme", "edition": "pro",
            "issued_at": "2020-01-01", "features": ["a"],
            "nonce": "n1", "signature": "a" * 88}
    assert lv.judged_licence_payload(base) is not None
    assert lv.judged_licence_payload(
        {**base, "expires_at": "2027-01-01"}) is not None
    for bad in ("banana", "2020-13-01", "2019-01-01", "20270101"):
        assert lv.judged_licence_payload(
            {**base, "expires_at": bad}) is None, bad
    assert lv.judged_licence_payload(
        {**base, "issued_at": "20200101"}) is None
