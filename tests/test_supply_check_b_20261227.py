"""supply-check-b 20261227 guard: residual shapes fail-closed."""
from __future__ import annotations

from src.security.supply_chain20 import (
    audit_lockfile, parse_vuln_report, sbom_check)

H = "a" * 64
PIN = f"alpha==1.0 --hash=sha256:{H}\n"


def test_lockfile_version_shape_judged():
    for ver in ("1.0@https://evil.example/x.whl", "../../evil",
                "banana!!", "1.0--extra-index-url=https://evil.example",
                "latest", "1.0.*"):
        r = audit_lockfile(f"alpha=={ver} --hash=sha256:{H}\n")
        assert r["ok"] is False and r["pinned"] == 0, ver
    assert audit_lockfile(
        f"alpha==1.0--hash=sha256:{H}\n")["ok"] is False
    for ver in ("1.0", "2!1.0rc1", "1.0.post1", "1.0+local.1",
                "0.8.0"):
        r = audit_lockfile(f"alpha=={ver} --hash=sha256:{H}\n")
        assert r["ok"] is True, ver
    # Extras are a legitimate pin shape, not unpinned.
    r = audit_lockfile(f"alpha[extra]==1.0 --hash=sha256:{H}\n")
    assert r["ok"] is True


def test_lockfile_trailing_garbage_and_marker():
    for tail in ("banana", "https://evil.example/x.whl"):
        r = audit_lockfile(f"alpha==1.0 {tail} --hash=sha256:{H}\n")
        assert r["ok"] is False, tail
    r = audit_lockfile(
        f"alpha==1.0; banana --hash=sha256:{H}\n")
    assert r["ok"] is False
    # A real environment marker stays legitimate.
    r = audit_lockfile(
        f"alpha==1.0 ; sys_platform == 'win32' --hash=sha256:{H}\n")
    assert r["ok"] is True


def test_lockfile_comment_continuation_hides_nothing():
    text = "# pad \\\nalpha>=9\n" + f"beta==1.0 --hash=sha256:{H}\n"
    r = audit_lockfile(text)
    assert r["ok"] is False and r["unpinned"]


def _sbom(lic, **comp):
    base = {"name": "a", "version": "1", "licenses": [lic]}
    base.update(comp)
    return {"bomFormat": "CycloneDX", "components": [base]}


def test_sbom_license_phrases_and_expression_syntax():
    for lic in ("Unknown license", "N/A", "proprietary",
                "no license", "-", "LicenseRef-Proprietary",
                "MIT OR", "((MIT", "MIT banana"):
        r = sbom_check(_sbom({"expression": lic}))
        assert r["ok"] is False and r["missing_license"] == ["a"], lic
    for lic in ("MIT", "MIT OR Apache-2.0",
                "GPL-2.0-only WITH Classpath-exception-2.0",
                "(MIT AND Apache-2.0)"):
        assert sbom_check(_sbom({"expression": lic}))["ok"] is True, lic
    r = sbom_check(_sbom({"license": {"name": "Apache License 2.0"}}))
    assert r["ok"] is True


def test_sbom_specversion_unknown_and_duplicate_norm():
    sbom = _sbom({"expression": "MIT"})
    sbom["specVersion"] = "banana"
    assert sbom_check(sbom)["ok"] is False
    sbom["specVersion"] = "1.5"
    assert sbom_check(sbom)["ok"] is True
    assert sbom_check(_sbom(
        {"expression": "MIT"}, version="latest"))["ok"] is False
    assert sbom_check(_sbom(
        {"expression": "MIT"}, name="unknown"))["ok"] is False
    dup = {"bomFormat": "CycloneDX", "components": [
        {"name": "foo.bar", "version": "1",
         "licenses": [{"expression": "MIT"}]},
        {"name": "foo-bar", "version": "1",
         "licenses": [{"expression": "MIT"}]}]}
    r = sbom_check(dup)
    assert r["ok"] is False and r["duplicates"]


def _vuln(vuln, package=None):
    return parse_vuln_report({"results": [{"packages": [
        {"package": package or {"name": "x"},
         "vulnerabilities": [vuln]}]}]}, source="osv")


def test_vuln_unjudged_severity_evidence_not_masked_by_low():
    for vuln in (
            {"id": "CVE-1", "severity": "low",
             "database_specific": {"cvss_score": "9.8"}},
            {"id": "CVE-1", "severity": "low",
             "database_specific": {"cvss_score": -5}},
            {"id": "CVE-1", "severity": "low",
             "database_specific": {"severity": "banana"}},
            {"id": "CVE-1", "severity": "low",
             "database_specific": "critical"}):
        r = _vuln(vuln)
        assert r["gate"] == "fail" and r["counts"]["unknown"] == 1, vuln
    # Real OSV severity list with a numeric CVSS score is judged.
    r = _vuln({"id": "CVE-1", "severity": [
        {"type": "CVSS_V3", "score": "9.8"}]})
    assert r["gate"] == "fail" and r["counts"]["critical"] == 1
    r = _vuln({"id": "CVE-1", "severity": [
        {"type": "CVSS_V3", "score": "2.0"}]})
    assert r["gate"] == "pass" and r["counts"]["low"] == 1
    # Present-but-garbage package version/ecosystem is unjudged.
    r = _vuln({"id": "CVE-1", "severity": "low"},
              package={"name": "x", "version": ["1"]})
    assert r["gate"] == "fail"
    r = _vuln({"id": "CVE-1", "severity": "low"},
              package={"name": "x", "version": "1",
                       "ecosystem": "PyPI"})
    assert r["gate"] == "pass"
