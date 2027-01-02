"""Wiring guard: operator/forensic/bench scripts e2e batches 1-2.

database-f93d236e8785: audit item 2 in
docs/database-not-verified-terminal-audit-20270101.md pinned ten
operator/forensic/bench scripts as NOT_VERIFIED full-e2e. Batch 1
wires six into .github/workflows/operator-scripts-e2e.yml, each
with an evidence line asserted in-step; this guard fails if a
step, trigger path, or evidence assertion is deleted, if the
re-aimed scripts regress to the deleted register/login contract,
or if a still-pinned script is quietly claimed wired.

Batch 2 (database-28b0e31a6d0d) re-aims audit_traceability_e2e
to local-session owner/employee scope and
usage_ledger_reconciliation to owner contract + stub provider
(Ollama wire shape, deterministic provider usage; not a real
Ollama model claim), both wired with evidence lines.
Batch 3 (database-ce278eaeecfd) re-aims local_attack_surface_e2e
to the local-session owner contract (kernel recovery rotate +
DACL named-pipe handoff) and wires it on a windows-2022 job with
seeded private-file DACL readback and negative controls that
must exit 1 (0/4); a Linux partial run prints no evidence line.
measure_coldstart_fsync stays out of CI: its face is a recorded
run on the target filesystem (tmpfs/overlay work dirs refused
by the script itself), disposition in the audit doc.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "operator-scripts-e2e.yml"
AUDIT = ROOT / "docs" / "database-not-verified-terminal-audit-20270101.md"

WIRED = (
    ("scripts/bench_audit_chain.py", "BENCH_AUDIT_CHAIN_EVIDENCE"),
    ("scripts/forensics_evidence_store_pollution.py",
     "FORENSICS_EVIDENCE"),
    ("scripts/acceptance/log_leak_scan.py", "LOG_LEAK_SCAN_EVIDENCE"),
    ("scripts/upgrade_drill.py", "UPGRADE_DRILL_EVIDENCE"),
    ("scripts/acceptance/audit_chain_key_e2e.py",
     "AUDIT_CHAIN_KEY_EVIDENCE"),
    ("scripts/lifespan_live_smoke.py", "LIFESPAN_SMOKE_EVIDENCE"),
    ("scripts/acceptance/audit_traceability_e2e.py",
     "AUDIT_TRACEABILITY_EVIDENCE"),
    ("scripts/acceptance/usage_ledger_reconciliation.py",
     "USAGE_LEDGER_EVIDENCE"),
    ("scripts/acceptance/local_attack_surface_e2e.py",
     "LOCAL_ATTACK_SURFACE_EVIDENCE"),
)

PINNED = (
    "measure_coldstart_fsync",
)


def _workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_workflow_wires_nine_scripts_with_evidence():
    text = _workflow()
    for script, evidence in WIRED:
        # Trigger path (push + pull_request) and the run step.
        assert text.count(f'"{script}"') >= 2, script
        assert f"python {script}" in text, script
        assert evidence in text, evidence
    assert "workflow_dispatch:" in text
    assert "recovery/ci-root-cause-20261231" in text


def test_forensics_face_cannot_fake_green_on_missing_store():
    text = _workflow()
    # Seeded store + NOT FOUND rejection + byte-identical proof.
    assert "frozen-audit-store.db" in text
    assert '"NOT FOUND" not in log' in text
    assert "store_sha256_unchanged" in text


def test_reaimed_scripts_use_local_session_owner_contract():
    chain = (ROOT / "scripts/acceptance/audit_chain_key_e2e.py"
             ).read_text(encoding="utf-8")
    assert "/v1/auth/local-session" in chain
    assert "/v1/accounts/register" not in chain
    assert "/v1/auth/login" not in chain
    assert "action=local_session" in chain
    assert "AUDIT_CHAIN_KEY_EVIDENCE" in chain
    lifespan = (ROOT / "scripts/lifespan_live_smoke.py"
                ).read_text(encoding="utf-8")
    assert "JARVIS_SMOKE_HEADLESS_PYTHON" in lifespan
    assert "LIFESPAN_SMOKE_EVIDENCE" in lifespan
    # Headless absence must fail, never silently skip.
    assert 'check("headless_available", False' in lifespan
    trace = (ROOT / "scripts/acceptance/audit_traceability_e2e.py"
             ).read_text(encoding="utf-8")
    assert "/v1/auth/local-session" in trace
    assert "AUDIT_TRACEABILITY_EVIDENCE" in trace
    # Deleted surfaces only as 404 negative controls, never as
    # a bootstrap path (no register/login helper calls).
    assert "deleted surface stays 404" in trace
    usage = (ROOT / "scripts/acceptance/usage_ledger_reconciliation.py"
             ).read_text(encoding="utf-8")
    assert "/v1/auth/local-session" in usage
    assert "USAGE_LEDGER_EVIDENCE" in usage
    assert "prompt_eval_count" in usage
    assert "NOT a real" in usage or "does NOT prove a real" in usage
    assert "ollama_ready" not in usage
    attack = (ROOT / "scripts/acceptance/local_attack_surface_e2e.py"
              ).read_text(encoding="utf-8")
    assert "/v1/auth/local-session" in attack
    assert "deleted surface stays 404" in attack
    assert "rotate_recovery_code" in attack
    assert "LOCAL_ATTACK_SURFACE_EVIDENCE" in attack
    assert "LOCAL_ATTACK_NEGATIVE_CONTROL_EVIDENCE" in attack
    # Evidence line is Windows-gated: Linux partial cannot claim.
    assert 'if not failed and os.name == "nt":' in attack
    # Register/login/rotate only as 404 negative controls.
    assert attack.count("/v1/accounts/register") == 1
    assert attack.count("/v1/auth/login") == 1


def test_pinned_scripts_not_claimed_wired():
    text = _workflow()
    audit = AUDIT.read_text(encoding="utf-8")
    for name in PINNED:
        # Named as pinned in the audit doc with its disposition;
        # never run as a workflow step yet.
        assert name in audit, name
        assert f"python scripts/{name}.py" not in text, name
        assert f"python scripts/acceptance/{name}.py" not in text, name
    assert "PINNED" in audit
    # measure_coldstart_fsync: script itself refuses non-target
    # filesystems; CI overlay numbers are never evidence.
    cold = (ROOT / "scripts/measure_coldstart_fsync.py"
            ).read_text(encoding="utf-8")
    assert "NON_TARGET_FILESYSTEMS" in cold
    assert "target_filesystem" in cold
    assert "COLDSTART_FSYNC_EVIDENCE" in cold
    assert "--allow-non-target-filesystem" in cold


def test_windows_job_is_real_windows_core():
    text = _workflow()
    assert "local-attack-surface-windows:" in text
    assert "runs-on: windows-2022" in text
    assert "--negative-control" in text
    assert "LOCAL_ATTACK_NEGATIVE_CONTROL_EVIDENCE checks=4 failed=4" in text
    assert "allow_missing_installed=False" in text
    # The skip flag must never be passed on the windows face.
    assert " --allow-missing-installed" not in text
    assert "restrict_to_current_user" in text
    assert "is_restricted_to_current_user" in text


def test_audit_bool_key_facts_not_redacted():
    # Run 53263890531: key_reentered/stored_key_resent booleans
    # were masked, audit could not prove re-entry vs resend.
    # Exact typed bool keeps; string values still mask.
    from src.common.audit_value import export_redact_or_none

    out = export_redact_or_none({
        "action": "key.base_url_changed",
        "key_reentered": True, "stored_key_resent": False,
        "api_key": "sk-secret123",
    })
    assert out["key_reentered"] is True
    assert out["stored_key_resent"] is False
    assert out["api_key"] == "[redacted]"
    out2 = export_redact_or_none({"key_reentered": "sk-secret123"})
    assert out2["key_reentered"] == "[redacted]"


def test_audit_projection_keeps_target_past_truncation():
    # Run 53252472888 root cause: stored details are key-sorted and
    # backup-export payloads exceed the 20-key projection cap, so
    # ``target`` (alphabetically late) was truncated away and the
    # audit API could not say who exported what.
    from src.common.audit_value import projection_redact

    details = dict(sorted({
        "action": "account.backup.export",
        "actor": "owner",
        "target": "owner",
        **{f"field_{i:02d}": i for i in range(22)},
    }.items()))
    projected = projection_redact(details)
    assert projected["action"] == "account.backup.export"
    assert projected["actor"] == "owner"
    assert projected["target"] == "owner"
    assert projected["_truncated_keys"] == 5
