"""sbom-check 20261227 guard: supply-chain gate shapes fail-closed."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from src.security.supply_chain20 import (
    audit_lockfile, parse_vuln_report, sbom_check)

ROOT = Path(__file__).resolve().parent.parent


def _gen():
    spec = importlib.util.spec_from_file_location(
        "generate_sbom", ROOT / "scripts" / "generate_sbom.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_sbom_garbage_components_not_ok():
    r = sbom_check({"bomFormat": "CycloneDX",
                    "components": ["junk", 42, None]})
    assert r["ok"] is False
    assert sbom_check({"bomFormat": "CycloneDX",
                       "components": []})["ok"] is False


def test_sbom_empty_license_shapes_missing():
    r = sbom_check({"bomFormat": "CycloneDX", "components": [
        {"name": "a", "version": "1", "licenses": [{"license": {}}]},
        {"name": "b", "version": "1", "licenses": ["false"]},
        {"name": "c", "version": "1", "licenses": [{"expression": ""}]},
        {"name": "d", "version": "1", "licenses": [{"license": {"id": "MIT"}}]},
        {"name": "e", "version": "1", "licenses": [{"expression": "Apache-2.0"}]},
    ]})
    assert r["ok"] is False
    assert r["missing_license"] == ["a", "b", "c"]


def test_sbom_container_name_no_secret_riding():
    r = sbom_check({"bomFormat": "CycloneDX", "components": [
        {"name": ["sk-secret123"], "version": "1", "licenses": []}]})
    assert r["ok"] is False
    assert "sk-secret123" not in json.dumps(r)


def test_lockfile_hashed_continuation_and_garbage():
    r = audit_lockfile(
        "alpha==1.2.3 \\\n    --hash=sha256:" + "a" * 64 + "\n"
        "beta==2.0 --hash=sha256:" + "b" * 64 + "\n"
        "gamma==3.0\n")
    assert r["pinned"] == 3
    assert r["missing_hash"] == ["gamma"]
    assert audit_lockfile(["alpha==1.0"])["ok"] is False
    assert audit_lockfile("")["ok"] is False
    assert audit_lockfile(None)["ok"] is False


def test_vuln_garbage_not_fake_pass():
    r = parse_vuln_report({"results": [
        "junk", {"packages": "abc"},
        {"packages": [{"package": {"name": "x"},
                       "vulnerabilities": "critical"}]}]}, source="osv")
    assert r["gate"] == "fail"
    clean = parse_vuln_report({"results": []}, source="osv")
    assert clean["gate"] == "pass"


def test_vuln_secret_not_riding_and_severity_judged():
    r = parse_vuln_report({"results": [{"packages": [
        {"package": {"name": ["sk-secret"]}, "vulnerabilities": [
            {"id": ["sk2"], "severity": ["critical"],
             "fixed": {"k": "sk3"}}]}]}]}, source="osv")
    assert "sk-secret" not in json.dumps(r)
    assert "sk2" not in json.dumps(r)
    assert "sk3" not in json.dumps(r)
    assert r["gate"] == "fail"


def test_generate_parse_duplicates_and_empty_fail(tmp_path):
    gen = _gen()
    req = tmp_path / "requirements.txt"
    req.write_text("alpha==1.0\nalpha==2.0\n", encoding="utf-8")
    with pytest.raises(ValueError):
        gen.parse_requirements(req)
    req.write_text("gamma==\n", encoding="utf-8")
    with pytest.raises(ValueError):
        gen.parse_requirements(req)
    sbom = tmp_path / "sbom.json"
    sbom.write_text(json.dumps({"bomFormat": "CycloneDX", "components": [
        {"name": "a", "version": "1"},
        {"name": "A", "version": "2"}]}), encoding="utf-8")
    with pytest.raises(ValueError):
        gen.sbom_components(sbom)
    sbom.write_text(json.dumps({"bomFormat": "CycloneDX", "components": [
        "junk"]}), encoding="utf-8")
    with pytest.raises(ValueError):
        gen.sbom_components(sbom)
