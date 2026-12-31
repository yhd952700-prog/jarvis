"""Release provenance attestation wiring (route G P0/P1, 2026-12-31).

Before this, cosign/attest/SLSA were absent everywhere and the SBOM had
no correspondence to any release artifact. The windows-installer job
now mints a Sigstore keyless SLSA provenance + CycloneDX SBOM
attestation for the exact installer/upgrade bytes it uploads. These
tests pin the wiring so it cannot silently decay: SHA-pinned action,
job-scoped write permissions only, subjects matching the uploaded
artifact paths, SBOM path existing, no PR trigger (attestations only
for dispatch/tag builds), and the runbook verify command.
"""
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[1]
WF = REPO / ".github" / "workflows" / "windows-installer.yml"
TEXT = WF.read_text(encoding="utf-8")


def test_attest_action_sha_pinned():
    m = re.search(r"uses:\s*actions/attest@([0-9a-f]{40})\s*#\s*v[\d.]+", TEXT)
    assert m, "actions/attest must be pinned by full commit SHA + version comment"


def test_attest_subjects_match_uploaded_artifacts():
    for subject in ("dist/installer/Jarvis-Setup-*.exe",
                    "dist/installer/jarvis-*-upgrade.zip"):
        # Once as attestation subject, once in the upload-artifact paths:
        # attested bytes must be exactly the uploaded bytes.
        assert TEXT.count(subject) >= 2, subject
    assert "sbom-path: docs/compliance/sbom-cyclonedx.json" in TEXT
    assert (REPO / "docs/compliance/sbom-cyclonedx.json").is_file()


def test_attest_permissions_job_scoped_only():
    # Top level stays least-privilege.
    assert re.search(r"^permissions:\n  contents: read$", TEXT, re.M)
    # Job-scoped write for OIDC + attestation storage, nothing else.
    writes = re.findall(r"^      ([\w-]+): write$", TEXT, re.M)
    assert sorted(writes) == ["attestations", "id-token"], writes


def test_no_pr_trigger_mints_attestations():
    trigger_block = TEXT.split("permissions:")[0]
    assert "pull_request" not in trigger_block
    assert "workflow_dispatch" in trigger_block
    assert 'tags: ["v*"]' in trigger_block


def test_attest_step_before_upload_and_fail_stop():
    attest_at = TEXT.index("actions/attest@")
    upload_at = TEXT.index("name: Upload installer artifact")
    assert attest_at < upload_at
    step = TEXT[attest_at:upload_at]
    assert "continue-on-error" not in step


def test_runbook_documents_verify_command():
    runbook = (REPO / "RELEASE-RUNBOOK.md").read_text(encoding="utf-8")
    assert "gh attestation verify" in runbook
    assert "--signer-workflow" in runbook
    assert "windows-installer.yml" in runbook
