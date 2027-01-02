"""Security-scan face guard: licence + official pins (batch 9).

gitleaks MIT 8.30.1 tarball sha256-pinned and trivy
Apache-2.0 0.77.0 image digest-pinned, same pin on every
surface (ci / ci-cd / tools-verify / security-scan-verify
/ pre-commit / security_gate / status exits). Both are
CI/dev gate tools, not shipped; SBOM carries them as
excluded oss-face components. Zero self-built deleted
honestly -- runtime leak_scan / sbom_value judgement
layers are product contract, not second scanners.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHA = "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"
TRIVY = ("aquasec/trivy:0.77.0@sha256:"
         "6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36")


def test_gitleaks_status_single_exit():
    from src.common.gitleaks_status import (
        TARBALL_SHA256, gitleaks_status)

    assert TARBALL_SHA256 == SHA
    status = gitleaks_status()
    assert status["provider"] == "gitleaks"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "8.30.1"
    assert status["bundled"] is False
    assert status["runs_gitleaks"] is False


def test_trivy_status_single_exit():
    from src.common.trivy_status import IMAGE, trivy_status

    assert IMAGE == TRIVY
    status = trivy_status()
    assert status["provider"] == "trivy"
    assert status["licence"] == "Apache-2.0"
    assert status["pinned_version"] == "0.77.0"
    assert status["bundled"] is False
    assert status["runs_trivy"] is False


def test_pins_same_on_every_surface():
    for rel in (".github/workflows/ci.yml",
                ".github/workflows/ci-cd.yml",
                ".github/workflows/tools-verify.yml",
                "scripts/security_scan_poc.py",
                "src/common/gitleaks_status.py"):
        assert SHA in (ROOT / rel).read_text(), rel
    for rel in (".github/workflows/ci.yml",
                ".github/workflows/ci-cd.yml",
                "scripts/security_scan_poc.py",
                "src/common/trivy_status.py"):
        assert TRIVY in (ROOT / rel).read_text(), rel
    pre = (ROOT / ".pre-commit-config.yaml").read_text()
    assert "https://github.com/gitleaks/gitleaks" in pre
    assert "rev: v8.30.1" in pre
    gate = (ROOT / "scripts/security_gate.py").read_text()
    assert 'GITLEAKS_PIN = "8.30.1"' in gate
    for rel in (".github/workflows/ci.yml",
                ".github/workflows/ci-cd.yml",
                ".github/workflows/tools-verify.yml",
                ".github/workflows/security-scan-verify.yml",
                "scripts/security_scan_poc.py"):
        text = (ROOT / rel).read_text()
        assert "8.24.3" not in text and "trivy:0.42.0" not in text, rel


def test_entries_registry_notice_sbom_same_batch():
    api = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert '"gitleaks-check"' in api
    assert '"trivy-check"' in api
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "- name: gitleaks\n    version: 8.30.1" in registry
    assert "- name: trivy\n    version: 0.77.0" in registry
    assert "batch 9" in registry
    notice = (ROOT / "NOTICE.md").read_text()
    assert "Gitleaks 8.30.1" in notice
    assert "Trivy 0.77.0" in notice
    sbom = (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text()
    assert "pkg:github/gitleaks/gitleaks@v8.30.1" in sbom
    assert "pkg:github/aquasecurity/trivy@v0.77.0" in sbom
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"gitleaks' not in pyproject  # gate binary, not shipped
    assert '"trivy' not in pyproject


def test_poc_and_workflow_whole_official_usage():
    poc = (ROOT / "scripts/security_scan_poc.py").read_text()
    for op in ('"dir"', '"git"', '"stdin"', "--redact",
               '"fs"', '"config"', "vuln,secret,misconfig",
               "HIGH,CRITICAL", "--exit-code", "NOT_VERIFIED",
               "never bundled"):
        assert op in poc, op
    # Temp-dir cleanup PermissionError防复发 (runs
    # 53225956335/53226630019): trivy must run as the
    # runner uid so its DB cache is runner-owned, and
    # cleanup errors must never mask the POC result.
    assert '"--user", f"{os.getuid()}:{os.getgid()}"' in poc
    assert "ignore_cleanup_errors=True" in poc
    wf = (ROOT / ".github/workflows"
          / "security-scan-verify.yml").read_text()
    assert "scripts/security_scan_poc.py" in wf
    assert "main" in wf and "recovery/ci-root-cause" in wf
    assert "contents: read" in wf
