"""License-check-b 20261227 guard: license gates must not fake-pass.

Probe-proven residuals: substring family matching let Summit/Permit
read as MIT, an empty --dist-path payload and egg-info-only payload
read GREEN, duplicate registry entries masked a missing
acknowledged, a registered entry without a license still counted as
registered, duplicate/container SBOM components silently won/rode,
and ScanCode empty/bare-string reports read clean while a one-letter
allowlist license exempted AGPL.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


verify = _load("verify_oss_licenses")
inventory = _load("license_inventory")
scancode = _load("scancode_gate")


def test_family_is_token_bounded_and_and_is_strictest():
    assert verify.family("Summit License") != "mit"
    assert verify.family("Proprietary Permit") != "mit"
    assert verify.lic_compatible("MIT", "Summit") is False
    assert verify.family("MIT AND BSL-1.1") == "bsl"
    assert verify.lic_compatible("MIT", "MIT AND AGPL-3.0") is False
    assert verify.lic_compatible("MIT OR Apache-2.0", "Apache-2.0") is True
    assert verify.lic_compatible(
        "MPL-2.0 AND (Apache-2.0 OR MIT)",
        "MPL-2.0 AND (Apache-2.0 OR MIT)",
    ) is True
    assert verify.lic_compatible(["MIT"], "MIT") is False
    assert verify.lic_compatible("MIT", ["MIT"]) is False


def _registry(path: Path, body: str) -> Path:
    path.write_text(
        "allow_licenses: [MIT]\nrestricted_licenses: [AGPL, BSL]\n" + body,
        encoding="utf-8",
    )
    return path


def test_empty_and_egg_info_payloads_do_not_read_green(tmp_path):
    sp = tmp_path / "sp"
    sp.mkdir()
    reg = _registry(
        tmp_path / "reg.yaml",
        "components:\n  - name: foo\n    license: MIT\n"
        "    category: x\n    risk: low\n",
    )
    assert verify.main(["--dist-path", str(sp), "--registry", str(reg)]) == 1
    (sp / "evil.egg-info").write_text(
        "Name: evil\nVersion: 1\nLicense: AGPL-3.0\n", encoding="utf-8"
    )
    assert verify.main(["--dist-path", str(sp), "--registry", str(reg)]) == 1


def test_duplicate_registry_and_container_ack_fail_closed(tmp_path):
    sp = tmp_path / "sp"
    di = sp / "foo-1.dist-info"
    di.mkdir(parents=True)
    (di / "METADATA").write_text(
        "Name: foo\nVersion: 1\nLicense: AGPL-3.0\n", encoding="utf-8"
    )
    dup = _registry(
        tmp_path / "dup.yaml",
        "components:\n"
        "  - name: foo\n    license: AGPL-3.0\n    category: x\n    risk: high\n"
        "  - name: Foo\n    license: AGPL-3.0\n    category: x\n    risk: high\n"
        "    acknowledged: ok\n",
    )
    assert verify.main(["--dist-path", str(sp), "--registry", str(dup)]) == 1
    container = _registry(
        tmp_path / "container.yaml",
        "components:\n  - name: foo\n    license: AGPL-3.0\n"
        "    category: x\n    risk: high\n    acknowledged: [x]\n",
    )
    assert verify.main(
        ["--dist-path", str(sp), "--registry", str(container)]
    ) == 1


def test_inventory_registered_requires_a_license(tmp_path):
    built = inventory.build_inventory({"foo": "1"}, {"foo": {"name": "foo"}})
    assert built["unregistered"] == ["foo"]
    assert built["items"][0]["registered"] is False
    assert built["items"][0]["license"] == "UNREGISTERED"

    sbom = tmp_path / "sbom.json"
    sbom.write_text(json.dumps({"components": [
        {"name": "foo", "version": "1"},
        {"name": "Foo", "version": "2"},
    ]}), encoding="utf-8")
    with pytest.raises(ValueError):
        inventory.parse_sbom(sbom)
    sbom.write_text(json.dumps({"components": [
        {"name": ["sk-secret"], "version": None},
    ]}), encoding="utf-8")
    with pytest.raises(ValueError) as exc:
        inventory.parse_sbom(sbom)
    assert "sk-secret" not in str(exc.value)

    registry_file = tmp_path / "oss-registry.yaml"
    registry_file.write_text(
        "components:\n  - name: foo\n    license: MIT\n    risk: low\n"
        "  - name: foo\n    license: AGPL-3.0\n    risk: high\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        inventory.parse_registry(registry_file)

    committed = {
        "count": 1,
        "unregistered": [],
        "items": [{"name": "foo", "version": "1",
                   "license": "MIT", "risk": "low", "registered": True}],
    }
    drift = inventory.check_drift(
        {"foo": "1"}, {"foo": "1", **inventory.NATIVE_COMPONENTS},
        committed, ported={}, dual={}, frontend={}, dev_gate={}, trimmed={}, oss_face={},
        registry={"foo": {"name": "foo", "license": "AGPL-3.0",
                          "risk": "high"}},
    )
    assert drift


def test_scancode_garbage_report_is_not_clean(tmp_path):
    with pytest.raises(scancode.GateError):
        scancode.parse_scancode_json({"files": []})
    findings = scancode.parse_scancode_json({"files": [
        {"path": "a.py", "type": "file", "license_expressions": "agpl-3.0"},
    ]})
    assert findings[0]["level"] == "block"
    with pytest.raises(scancode.GateError):
        scancode.parse_scancode_json({"files": ["agpl"]})
    with pytest.raises(scancode.GateError):
        scancode.parse_scancode_json({"files": [
            {"path": "a.py", "type": "directory",
             "detected_license_expression": "agpl-3.0"},
        ]})
    allow = tmp_path / "allow.json"
    allow.write_text(json.dumps([
        {"path": "a.py", "license": "g", "reason": "x"},
    ]), encoding="utf-8")
    with pytest.raises(scancode.GateError):
        scancode.load_allowlist(allow)
    for expr in ("BSL-1.1", "FSL-1.1", "Commons Clause",
                 "source available", "Elastic License 2.0"):
        assert scancode.classify_expression(expr) == "block", expr
    assert scancode.collect_scan_errors({"errors": "boom", "files": []}) == ["boom"]
