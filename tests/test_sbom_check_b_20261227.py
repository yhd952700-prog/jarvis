"""sbom-check-b guard: residual exact/secret/unbounded shapes."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from src.security.supply_chain20 import (
    audit_lockfile, parse_vuln_report, sbom_check)

ROOT = Path(__file__).resolve().parent.parent
SECRET = "sk-" + "proj-" + "X" * 24
HASH = "a" * 64


def _gen():
    spec = importlib.util.spec_from_file_location(
        "generate_sbom", ROOT / "scripts" / "generate_sbom.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_sbom_secret_bidi_nameless_duplicate_not_ok():
    r = sbom_check({"bomFormat": "CycloneDX", "components": [
        {"name": SECRET, "version": "1", "licenses": []},
        {"name": "evil\u202egnp", "version": "1", "licenses": []},
        {"licenses": [{"license": {"id": "MIT"}}]},
        {"name": "dup", "version": "1",
         "licenses": [{"license": {"id": "MIT"}}]},
        {"name": "DUP", "version": "2",
         "licenses": [{"license": {"id": "MIT"}}]},
        {"name": "lic", "version": "1",
         "licenses": [{"expression": SECRET}]},
    ]})
    assert r["ok"] is False
    assert SECRET not in json.dumps(r)
    assert "\u202e" not in json.dumps(r)
    assert r["duplicates"] == ["DUP"]


def test_sbom_evil_bomformat_and_unbounded_licenses():
    class EvilStr(str):
        def __eq__(self, other):
            raise AssertionError("evil eq hook ran")
        __hash__ = str.__hash__

    r = sbom_check({"bomFormat": EvilStr("CycloneDX"), "components": [
        {"name": "a", "version": "1",
         "licenses": [{"license": {"id": "MIT"}}]}]})
    assert r["ok"] is False
    r = sbom_check({"bomFormat": "CycloneDX", "components": [
        {"name": "a", "version": "1",
         "licenses": [{"license": {}}] * 5000}]})
    assert r["ok"] is False


def test_lockfile_inline_option_arbitrary_and_secret():
    r = audit_lockfile(
        f"alpha==1.0 --hash=sha256:{HASH} "
        "--extra-index-url=https://evil.example/simple\n")
    assert r["ok"] is False
    assert r["unsafe_options"] == ["--extra-index-url"]
    assert "evil.example" not in json.dumps(r)
    assert audit_lockfile(
        f"alpha===1.0 --hash=sha256:{HASH}\n")["ok"] is False
    r = audit_lockfile(f"alpha=={SECRET} --hash=sha256:{HASH}\n")
    assert r["ok"] is False
    assert SECRET not in json.dumps(r)
    assert audit_lockfile(
        f"alpha==1.0 --hash=sha256:{HASH}garbage\n")["ok"] is False


def test_vuln_nested_unbounded_and_secret():
    rep = {"results": [{"packages": [
        {"package": {"name": "x"}, "vulnerabilities": []}] * 200000}]}
    assert parse_vuln_report(rep, source="osv")["gate"] == "fail"
    r = parse_vuln_report({"results": [{"packages": [
        {"package": {"name": "x"}, "vulnerabilities": [
            {"id": SECRET, "severity": "low"}]}]}]}, source="osv")
    assert r["gate"] == "fail"
    assert SECRET not in json.dumps(r)
    r = parse_vuln_report({"results": [{"packages": [
        {"vulnerabilities": [
            {"id": "CVE-1", "severity": "low"}]}]}]}, source="osv")
    assert r["gate"] == "fail"


def test_generate_fail_closed_residuals(tmp_path):
    gen = _gen()
    req = tmp_path / "requirements.txt"
    for text in ("alpha>=1\ngamma==1.0\n",
                 "--extra-index-url=https://evil.example\ngamma==1.0\n",
                 "beta @ https://evil.example/b.whl\ngamma==1.0\n",
                 "a b==1.0\n", "epsilon===2.0\n",
                 f"{SECRET}==1.0\n", f"delta=={SECRET}\n"):
        req.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError):
            gen.parse_requirements(req)
    sbom = tmp_path / "sbom.json"
    sbom.write_text(
        '{"bomFormat":"CycloneDX","components":'
        '[{"name":"a","name":"b","version":"1"}]}', encoding="utf-8")
    with pytest.raises(ValueError):
        gen.sbom_components(sbom)
    for payload in ({"bomFormat": "CycloneDX", "components": []},
                    {"bomFormat": "CycloneDX", "components": [
                        {"name": "a", "version": ""}]},
                    {"bomFormat": "CycloneDX", "components": [
                        {"name": SECRET, "version": "1"}]}):
        sbom.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(ValueError):
            gen.sbom_components(sbom)
