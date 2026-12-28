"""supply-check-e 20261227 guard: residual shapes fail-closed."""
from __future__ import annotations

from src.security.supply_chain20 import (
    audit_lockfile, parse_vuln_report, sbom_check)

H = "a" * 64


def _comp(name, version="1.0", lic="MIT"):
    return {"name": name, "version": version,
            "licenses": [{"license": {"id": lic}}]}


def _sbom(*comps, spec="1.5"):
    return {"bomFormat": "CycloneDX", "specVersion": spec,
            "components": list(comps)}


def test_sbom_shadow_identity_and_invisible_names():
    # NFD/NFC and NBSP spellings are one component, not two.
    assert sbom_check(_sbom(_comp("café"),
                            _comp("café")))["ok"] is False
    assert sbom_check(_sbom(_comp("foo bar"),
                            _comp("foo\u00a0bar")))["ok"] is False
    for name in ("foo\u034fbar", "foo\ufffe", "foo\ufdd0",
                 "\u0301\u0301", "foo\ufe0f"):
        assert sbom_check(_sbom(_comp(name)))["ok"] is False, name
    assert sbom_check(_sbom(_comp("café")))["ok"] is True


def test_sbom_version_and_spec_shape():
    for ver in ("banana!!", "banana", "https://evil.example/x",
                "1.0 2.0", "==1.0"):
        assert sbom_check(_sbom(_comp("foo", ver)))["ok"] is False, ver
    for ver in ("1.0", "v1.2.3", "1.2.3-beta.1+build.5",
                "a" * 40, "2!1.0rc1", "3.19.1-r0"):
        assert sbom_check(_sbom(_comp("foo", ver)))["ok"] is True, ver
    assert sbom_check(_sbom(_comp("foo"), spec="1.99"))["ok"] is False
    assert sbom_check(_sbom(_comp("foo"), spec="1.6"))["ok"] is True


def test_sbom_license_empty_claim_spellings():
    for lic in ("Proprietary-ish", "All rights reserved",
                "Custom proprietary license"):
        assert sbom_check(_sbom(_comp("foo", lic=lic)))["ok"] is False, lic
    for lic in ("MIT", "Apache-2.0", "BSD-3-Clause"):
        assert sbom_check(_sbom(_comp("foo", lic=lic)))["ok"] is True, lic
    named = {"name": "foo", "version": "1.0", "licenses": [
        {"license": {"name": "MIT License"}}]}
    assert sbom_check(_sbom(named))["ok"] is True


def test_lockfile_marker_grammar():
    for marker in ("python_version == '3.8' == '3.9'",
                   "and and and python_version == '3'",
                   "python_version < '3' or or os_name == 'posix'",
                   "not not python_version == '3'",
                   "python_version == '3' and",
                   "(python_version == '3'"):
        r = audit_lockfile(f"foo==1.0 --hash=sha256:{H} ; {marker}\n")
        assert r["ok"] is False, marker
    for marker in ("python_version < '3.8'",
                   "sys_platform == 'win32' and python_version >= '3.9'",
                   "not (os_name == 'nt' or extra == 'x')",
                   "'win32' == sys_platform"):
        r = audit_lockfile(f"foo==1.0 --hash=sha256:{H} ; {marker}\n")
        assert r["ok"] is True, marker


def _vuln(vulns, package=None):
    return {"results": [{"packages": [{
        "package": package or {"name": "foo", "version": "1.0",
                               "ecosystem": "PyPI"},
        "vulnerabilities": vulns}]}]}


def test_vuln_duplicate_and_shape():
    dup = parse_vuln_report(_vuln([
        {"id": "CVE-1", "severity": "low"},
        {"id": "CVE-1", "severity": "low"}]), source="osv")
    assert dup["total"] == 1 and dup["counts"]["low"] == 1
    # A repeated id with a worse severity keeps the worst.
    worse = parse_vuln_report(_vuln([
        {"id": "CVE-1", "severity": "low"},
        {"id": "CVE-1", "severity": "critical"}]), source="osv")
    assert worse["total"] == 1 and worse["gate"] == "fail"
    assert worse["counts"]["critical"] == 1
    for fixed in ("banana!!", "https://evil.example/x"):
        r = parse_vuln_report(_vuln([
            {"id": "CVE-1", "severity": "low", "fixed": fixed}]),
            source="osv")
        assert r["gate"] == "fail", fixed
    r = parse_vuln_report(_vuln(
        [{"id": "CVE-1", "severity": "low", "fixed": "1.0.1"}]),
        source="osv")
    assert r["gate"] == "pass"
    r = parse_vuln_report(_vuln(
        [{"id": "CVE-1", "severity": "low"}],
        package={"name": "foo", "ecosystem": "Not A Real Ecosystem!!"}),
        source="osv")
    assert r["gate"] == "fail"


def test_duplicate_scan_not_quadratic():
    import time
    comps = [_comp(f"pkg{i}") for i in range(1024)] * 20
    start = time.time()
    r = sbom_check(_sbom(*comps))
    assert time.time() - start < 2.0
    assert len(r["duplicates"]) == 1024
