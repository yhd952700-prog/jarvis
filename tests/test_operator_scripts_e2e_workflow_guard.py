"""Wiring guard: operator/forensic/bench scripts e2e batch 1.

database-f93d236e8785: audit item 2 in
docs/database-not-verified-terminal-audit-20270101.md pinned ten
operator/forensic/bench scripts as NOT_VERIFIED full-e2e. Batch 1
wires six into .github/workflows/operator-scripts-e2e.yml, each
with an evidence line asserted in-step; this guard fails if a
step, trigger path, or evidence assertion is deleted, if the
re-aimed scripts regress to the deleted register/login contract,
or if a still-pinned script is quietly claimed wired.

Still pinned (per-script disposition in the audit doc):
audit_traceability_e2e (multi-account tree deleted),
local_attack_surface_e2e (Windows DACL/named-pipe core),
usage_ledger_reconciliation (needs local Ollama model),
measure_coldstart_fsync (filesystem-class bench numbers).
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
)

PINNED = (
    "audit_traceability_e2e",
    "local_attack_surface_e2e",
    "usage_ledger_reconciliation",
    "measure_coldstart_fsync",
)


def _workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_workflow_wires_six_scripts_with_evidence():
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


def test_pinned_scripts_not_claimed_wired():
    text = _workflow()
    audit = AUDIT.read_text(encoding="utf-8")
    for name in PINNED:
        # Named as pinned in the audit doc with its disposition;
        # never run as a workflow step in batch 1.
        assert name in audit, name
        assert f"python scripts/{name}.py" not in text, name
        assert f"python scripts/acceptance/{name}.py" not in text, name
    assert "PINNED" in audit
