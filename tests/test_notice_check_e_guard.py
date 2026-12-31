"""notice-check-e guards: shadow classifier spacing masking a
restrictive declaration, split-secret riding license/home cells,
Boost/CC-BY/public-domain inconsistency with license_value,
dist-info dirname vs METADATA mismatch, unbounded classifiers,
non-canonical IP home, malformed version, unjudged inline hash.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "packaging"))

from src.common import notice_value as nv  # noqa: E402
import third_party_notices as tpn  # noqa: E402

TOKEN = "abcdefghijklmnopqrstuvwxyz0123456789"


def test_split_secret_and_shadow_spelling():
    assert nv.judged_license(f"MIT sk- {TOKEN}") is None
    assert nv.judged_license(f"MIT sk-\u00a0{TOKEN}") is None
    assert nv.judged_license(f"MIT sk-\u0301{TOKEN}") is None
    assert nv.judged_home(
        f"https://example.com/sk-/{TOKEN}") == ""
    # Fullwidth canonical spelling reads the same license.
    assert nv.restrictive_license("ＭＩＴ") is False
    assert nv.restrictive_license("ＧＰＬ-3.0") is True
    assert nv.known_exception("ｃlasspath-exception-2.0") is True
    assert nv.restrictive_license(
        "Apache-2.0 WITH ｌｌｖｍ-exception") is False


def test_classifier_shadow_spacing_not_masked():
    for classifier in (
            "License:: OSI Approved::GPL-3.0",
            "License\t::\tOSI Approved\t::\tGPL-3.0",
            "License\u00a0::\u00a0OSI Approved\u00a0::\u00a0GPL-3.0"):
        declared = tpn._declared_licenses({
            "license-expression": ["MIT"],
            "classifier": [classifier]})
        assert any(nv.restrictive_license(d) for d in declared), \
            classifier
    # Standard permissive classifier still reads permissive.
    declared = tpn._declared_licenses({
        "classifier": ["License::OSI Approved::MIT License"]})
    assert declared == ["MIT"]


def test_permissive_families_consistent_with_license_value():
    for text in ("BSL-1.0", "Boost Software License 1.0",
                 "CC-BY-4.0", "Public Domain"):
        assert nv.restrictive_license(text) is False, text
    # Business Source shorthand stays restrictive.
    assert nv.restrictive_license("BSL-1.1") is True
    assert nv.restrictive_license("CC-BY-NC-4.0") is True


def test_collect_dirname_mismatch_and_classifier_bound(tmp_path):
    sp = tmp_path / "site-packages"
    sp.mkdir()
    di = sp / "evilpkg-9.9.dist-info"
    di.mkdir()
    (di / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: innocent\nVersion: 1.0\n"
        "License-Expression: MIT\n")
    (di / "LICENSE").write_text("MIT text")
    with pytest.raises(SystemExit):
        tpn.collect(sp)

    di.rename(sp / "innocent-1.0.dist-info")
    many = sp / "many-1.0.dist-info"
    many.mkdir()
    classifiers = "\n".join(
        "Classifier: License :: OSI Approved :: MIT License"
        for _ in range(5000))
    (many / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: many\nVersion: 1.0\n"
        + classifiers + "\n")
    (many / "LICENSE").write_text("MIT text")
    with pytest.raises(SystemExit):
        tpn.collect(sp)


def test_home_noncanonical_ip_and_version_shape():
    for bad in ("https://2130706433/admin",
                "https://0x7f000001/admin",
                "https://0177.0.0.1/admin",
                "https://[fe80::1%25eth0]/"):
        assert nv.judged_home(bad) == "", bad
    assert nv.judged_home("https://127.0.0.1:8443/x")
    assert nv.judged_home("https://[::1]/x")
    assert nv.judged_version("1.0.") is None
    assert nv.judged_version("1..0") is None
    assert nv.judged_version("1!2.0+local.1") == "1!2.0+local.1"


def test_pins_inline_hash_and_duplicate_extras():
    assert nv.judged_pins(
        "a==1.0 --hash=sha256:abcdef0123\n") == {"a": "1.0"}
    for bad in ("a==1.0 --hash=garbage\n",
                "a==1.0 --hash=SHA256:abcdef\n",
                f"a==1.0 --hash=sha256:zz{TOKEN}\n",
                "a[x,X]==1.0\n"):
        with pytest.raises(ValueError):
            nv.judged_pins(bad)
    # A single leading BOM is a file encoding mark, not a name.
    assert nv.judged_pins("\ufeffa==1.0\n") == {"a": "1.0"}
