"""License-check-c 20261227 guard: residual exact/secret/unbounded shapes.

Probe-proven: secret/bidi names and versions rode registry/SBOM/
ScanCode output, evil-bool classify crashed with secret text,
substring markers false-blocked, registry returned aliased raw
rows, drift accepted bool count/container unregistered/unbounded
items, allowlist accepted traversal duplicates, scan errors were
unbounded, and a signed licence with secret licensee/edition/
features, future issued_at, evil-dict payload, garbage revocations
and duplicate-key/oversized licence files read valid or crashed.
"""
from __future__ import annotations

import base64
import json

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src.common import license_value as lv
from src.licensing import license as lic

SECRET = "sk-proj-1234567890abcdefghij"


def _keys():
    key = Ed25519PrivateKey.generate()
    return (base64.b64encode(key.private_bytes_raw()).decode(),
            base64.b64encode(key.public_key().public_bytes_raw()).decode())


def test_exact_text_secret_unsafe_and_giant_padding():
    assert lv.exact_text(SECRET) is None
    assert lv.exact_text("MIT\u202eGPL") is None
    assert lv.exact_text(" " * 100000 + "MIT") is None
    assert lv.license_family(SECRET) == ""
    assert lv.lic_compatible(SECRET, SECRET) is False
    with pytest.raises(ValueError):
        lv.judged_registry({"allow_licenses": ["MIT"],
                            "restricted_licenses": [],
                            "components": [{"name": SECRET,
                                            "license": "MIT"}]})
    with pytest.raises(ValueError):
        lv.judged_sbom_components(
            {"components": [{"name": "a", "version": SECRET}]})


def test_classify_token_bounded_and_evil_bool():
    # Substring markers do not block; unknown terms warn (d).
    assert lv.classify_scancode_expression("xagplx") == "warn"
    assert lv.classify_scancode_expression("gplish") == "warn"
    assert lv.classify_scancode_expression("agpl-3.0") == "block"
    assert lv.classify_scancode_expression("cc-by-nc-4.0") == "block"
    assert lv.classify_scancode_expression("gpl-2.0") == "warn"
    assert lv.classify_scancode_expression("business source license") == "block"

    class Evil:
        def __bool__(self):
            raise RuntimeError(SECRET)

    assert lv.classify_scancode_expression(Evil()) == "block"
    assert lv.classify_scancode_expression(None) == "ok"
    assert lv.classify_scancode_expression("") == "ok"


def test_registry_plain_copy_and_drift_shapes():
    reg = {"allow_licenses": ["MIT"], "restricted_licenses": [],
           "components": [{"name": "foo", "license": "MIT",
                           "acknowledged": "ok", "extra": SECRET}]}
    _allow, _restricted, comps = lv.judged_registry(reg)
    assert comps["foo"] == {"name": "foo", "license": "MIT",
                            "acknowledged": "ok"}
    reg["components"][0]["license"] = "AGPL"
    assert comps["foo"]["license"] == "MIT"
    drift = lv.judged_inventory_drift(
        {"items": [{"name": "a", "version": "1", "license": "MIT",
                    "registered": True}],
         "unregistered": [{"x": SECRET}], "count": True}, {"a": "1"})
    assert drift
    big = {"items": [{"name": f"a{i}", "version": "1", "license": "MIT",
                      "registered": True} for i in range(100001)],
           "unregistered": [], "count": 100001}
    assert lv.judged_inventory_drift(big, {})


def test_allowlist_path_and_scan_bounds():
    with pytest.raises(ValueError):
        lv.judged_allowlist([{"path": "../../etc/passwd",
                              "license": "AGPL", "reason": "x"}])
    with pytest.raises(ValueError):
        lv.judged_allowlist([
            {"path": "a.py", "license": "AGPL", "reason": "x"},
            {"path": "a.py", "license": "AGPL", "reason": "y"}])
    with pytest.raises(ValueError):
        lv.judged_scan_errors({"errors": [f"e{i}" for i in range(10001)]})
    findings = lv.judged_scancode_findings({"files": [
        {"path": "a.py", "type": "file", "license_expressions": ["MIT"]},
        {"path": "a.py", "type": "file", "license_expressions": ["MIT"]}]})
    assert len(findings) == 1


def test_signed_licence_shape_judged():
    priv, pub = _keys()
    good = lic.issue_license(priv, licensee="Acme", features=["sync"])
    assert lic.verify_license_payload(
        good, public_key_b64=pub, revoked=set())["status"] == "valid"
    for kwargs in ({"licensee": SECRET}, {"licensee": "Acme",
                                          "edition": SECRET},
                   {"licensee": "Acme", "features": [SECRET]},
                   {"licensee": "Acme", "features": ["x" * 1000]},
                   {"licensee": "Acme", "issued_at": "2999-01-01"},
                   {"licensee": "Acme", "features": [123]}):
        with pytest.raises(ValueError):
            lic.issue_license(priv, **kwargs)

    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError(SECRET)

    assert lic.verify_license_payload(
        EvilDict(good), public_key_b64=pub, revoked=set())["status"] == "invalid"
    extra = dict(good, admin=True)
    assert lic.verify_license_payload(
        extra, public_key_b64=pub, revoked=set())["status"] == "invalid"
    assert lic.verify_license_payload(
        good, public_key_b64=pub, revoked=[good["nonce"]])["status"] == "invalid"


def test_licence_and_revocations_files_bounded_strict(tmp_path):
    priv, pub = _keys()
    dup = tmp_path / "dup.json"
    dup.write_text('{"licensee":"a","licensee":"b","signature":"x"}',
                   encoding="utf-8")
    assert lic.verify_license(dup, public_key_b64=pub)["status"] == "invalid"
    big = tmp_path / "big.json"
    big.write_text('{"signature":"' + "A" * 100000 + '"}', encoding="utf-8")
    assert lic.verify_license(big, public_key_b64=pub)["status"] == "invalid"

    class EvilPath:
        def __fspath__(self):
            raise RuntimeError(SECRET)

    assert lic.verify_license(EvilPath(), public_key_b64=pub)["status"] == "invalid"
    rev = tmp_path / "rev.json"
    rev.write_text(json.dumps([{"x": SECRET}, 123, None, True,
                               " nonce1 ", SECRET]
                              + [f"n{i}" for i in range(20000)]),
                   encoding="utf-8")
    loaded = lic.load_revocations(rev)
    assert loaded == {"nonce1"} or len(loaded) <= 10000
    assert all(SECRET not in item for item in loaded)
