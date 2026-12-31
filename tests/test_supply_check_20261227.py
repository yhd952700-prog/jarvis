"""supply-check 20261227 guard: supply residual shapes fail-closed."""
from __future__ import annotations

from src.security.supply_chain20 import (
    audit_lockfile, parse_vuln_report, sbom_check)

H = "a" * 64
PIN = f"alpha==1.0 --hash=sha256:{H}\n"


def test_lockfile_option_lines_not_skipped():
    for opt in ("--index-url https://evil.example/simple",
                "--extra-index-url https://evil.example/simple",
                "--find-links https://evil.example/wheels",
                "--trusted-host evil.example",
                "-e git+https://evil.example/x.git#egg=evil",
                "-r other-unpinned.txt",
                "-c constraints.txt"):
        r = audit_lockfile(opt + "\n" + PIN)
        assert r["ok"] is False, opt
        assert r["unsafe_options"], opt
    assert audit_lockfile(PIN)["ok"] is True


def test_lockfile_hash_exact_and_not_in_comment():
    assert audit_lockfile(
        "alpha==1.0 --hash=sha256:" + "a" * 16 + "\n")["ok"] is False
    assert audit_lockfile(
        "alpha==1.0 --hash=sha256:" + "a" * 65 + "\n")["ok"] is False
    r = audit_lockfile(f"alpha==1.0 # --hash=sha256:{H}\n")
    assert r["ok"] is False and r["missing_hash"] == ["alpha"]


def test_lockfile_wildcard_and_duplicate_pins():
    assert audit_lockfile(
        f"alpha==* --hash=sha256:{H}\n")["ok"] is False
    assert audit_lockfile(
        f"alpha==1.* --hash=sha256:{H}\n")["ok"] is False
    r = audit_lockfile(PIN + f"Alpha==2.0 --hash=sha256:{'b' * 64}\n")
    assert r["ok"] is False and r["duplicates"]


def test_sbom_noassertion_license_missing():
    for lic in ({"expression": "NOASSERTION"},
                {"expression": "false"},
                {"license": {"id": "NONE"}},
                {"license": {"name": "Unknown"}}):
        r = sbom_check({"bomFormat": "CycloneDX", "components": [
            {"name": "a", "version": "1", "licenses": [lic]}]})
        assert r["ok"] is False and r["missing_license"] == ["a"], lic
    ok = sbom_check({"bomFormat": "CycloneDX", "components": [
        {"name": "a", "version": "1",
         "licenses": [{"expression": "MIT OR Apache-2.0"}]}]})
    assert ok["ok"] is True


def test_vuln_severity_takes_max_not_lowest():
    r = parse_vuln_report({"results": [{"packages": [
        {"package": {"name": "x"}, "vulnerabilities": [
            {"id": "CVE-1", "severity": "low",
             "database_specific": {"severity": "critical"}}]}]}]},
        source="osv")
    assert r["gate"] == "fail"
    assert r["counts"]["critical"] == 1 and r["counts"]["low"] == 0
    r2 = parse_vuln_report({"results": [{"packages": [
        {"package": {"name": "x"}, "vulnerabilities": [
            {"id": "CVE-2", "severity": "low",
             "database_specific": {"cvss_score": 9.8}}]}]}]},
        source="osv")
    assert r2["gate"] == "fail" and r2["counts"]["critical"] == 1


def test_lockfile_unbounded_text_fail_closed():
    text = "".join(f"pkg{i}==1.0 --hash=sha256:{H}\n"
                   for i in range(30000))
    r = audit_lockfile(text)
    assert r["ok"] is False


def test_gateway_lockfile_no_truncation_fake_ok():
    import pytest
    from fastapi import HTTPException
    from src.gateway.security_cluster import _assess
    text = PIN + "# pad\n" * 4000 + "beta>=2.0\n"
    assert len(text) > 20000
    with pytest.raises(HTTPException):
        _assess("lockfile", {"text": text}, None)
    r = _assess("lockfile", {"text": ["sk-secret"]}, None)
    assert r["ok"] is False
    r = _assess("vuln_report",
                {"report": {"results": []}, "source": ["osv"]}, None)
    assert r["gate"] == "fail"
