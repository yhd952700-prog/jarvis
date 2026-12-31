"""Trivy audit guard: Trivy JSON admitted to the same fail-closed
supply-chain gate as OSV (queue 96, 20261229)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.sbom_value import judged_trivy_report  # noqa: E402


def _report(**result):
    base = {"Target": "requirements.txt", "Class": "lang-pkgs",
            "Type": "pip"}
    base.update(result)
    return {"SchemaVersion": 2, "ArtifactName": "jarvis",
            "ArtifactType": "filesystem", "Results": [base]}


def test_clean_report_passes():
    out = judged_trivy_report(_report(Vulnerabilities=[]))
    assert out["gate"] == "pass" and out["total"] == 0


def test_high_vuln_fails_and_dedups_worst():
    vuln = {"VulnerabilityID": "CVE-2026-0001", "PkgName": "demo",
            "InstalledVersion": "1.0", "FixedVersion": "1.1",
            "Severity": "LOW"}
    worse = dict(vuln, Severity="HIGH")
    out = judged_trivy_report(
        _report(Vulnerabilities=[vuln, worse]))
    assert out["gate"] == "fail"
    assert out["total"] == 1
    assert out["counts"]["high"] == 1
    assert out["findings"][0]["fixed"] == "1.1"


def test_secret_finding_fails_without_leaking_match():
    out = judged_trivy_report(_report(Secrets=[{
        "RuleID": "aws-access-key-id", "Category": "AWS",
        "Severity": "CRITICAL", "Title": "AWS Access Key ID",
        "Match": "AKIA-EXAMPLE-SECRET-VALUE"}]))
    assert out["gate"] == "fail"
    assert "AKIA-EXAMPLE-SECRET-VALUE" not in repr(out)
    assert out["secrets"] == 1


def test_unknown_severity_and_garbage_fail_closed():
    out = judged_trivy_report(_report(Vulnerabilities=[{
        "VulnerabilityID": "CVE-2026-0002", "PkgName": "demo",
        "InstalledVersion": "1.0", "Severity": "WHATEVER"}]))
    assert out["gate"] == "fail"
    assert judged_trivy_report("junk")["gate"] == "fail"
    assert judged_trivy_report({"Results": "junk"})["gate"] == "fail"
    assert judged_trivy_report(None)["gate"] == "fail"
