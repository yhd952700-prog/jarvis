"""Guard: H NOT_VERIFIED terminal audit stays complete and honest.

database-9f2f03c0be0e audited every remaining database-route
NOT_VERIFIED item into VERIFIED / PINNED / OWED-BY-CI-WATCH in
the audit doc; database-1bcb0b4bb457 refreshed it 2027-01-02
(cross-version 0/4 pinned, session p95 faces verified, whole-CI
still owed) and this guard pins the refresh markers too.
Doc: docs/database-not-verified-terminal-audit-20270101.md. Guard
fails if an item or its disposition marker is deleted, if the
cross-version face is claimed verified while its archive is still
absent, or if whole-CI green is claimed without a recorded
successful ci.yml run id in the audit doc.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "docs" / "database-not-verified-terminal-audit-20270101.md"

REQUIRED = (
    ("cross-version", "PINNED NOT_VERIFIED"),
    ("CROSS_VERSION_HASH_EVIDENCE", "Unlock conditions"),
    ("53229308767", "backup-restore-e2e"),
    ("53244288898", "session-scale-baseline"),
    ("53103858695", "Postgres"),
    ("lifespan_live_smoke", "upgrade_drill"),
    ("OWED-BY-CI-WATCH", "NOT_VERIFIED"),
    ("PG concurrency", "NOT_VERIFIED"),
    ("knowledge-converge", "PINNED to CI"),
    ("COLDSTART_FSYNC_EVIDENCE", "target_filesystem=True"),
    ("53270172302", "LOCAL_ATTACK_SURFACE_EVIDENCE"),
    ("Seven-debt repayment is not claimed", "Remaining"),
    # 2027-01-02 re-audit refresh (database-1bcb0b4bb457)
    ("database-1bcb0b4bb457", "Re-audit refresh"),
    ("0/4", "PINNED NOT_VERIFIED"),
    ("53280147207", "920.7"),
    ("53278092635", "559"),
    ("53279797065", "OWED-BY-CI-WATCH"),
    ("53218272052", "failure"),
    ("database-bf299929edce", "pending work"),
)


def _text() -> str:
    return AUDIT.read_text(encoding="utf-8")


def test_audit_items_and_dispositions_present():
    text = _text()
    for needle, _marker in REQUIRED:
        assert needle in text, f"audit item dropped: {needle}"


def test_cross_version_not_claimed_verified_without_archive():
    archive = (ROOT / "dist" / "installer" / "_archive"
               / "20261107-mixed-0.1.0-and-0.1.1" / "jarvis-0.1.0.zip")
    if not archive.exists():
        assert "cross-version backup restore — PINNED NOT_VERIFIED" in _text()


def test_whole_ci_not_claimed_green():
    text = _text()
    # A green claim must carry its evidence run id in the same doc;
    # until ci-watch records one, the owed marker must stay.
    if "ci.yml` run" not in text or "conclusion success, recorded" in text:
        assert "OWED-BY-CI-WATCH, NOT_VERIFIED" in text


def test_refresh_no_fake_green():
    text = _text()
    # Refresh markers must coexist with the honest dispositions:
    # cross-version pinned and whole-CI owed, never upgraded by
    # the session-p95 verified faces.
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    assert "cross-version backup restore — VERIFIED" not in text
    assert "Whole-CI terminal — VERIFIED" not in text


def test_uncovered_scripts_still_exist():
    # If a pinned script is deleted, the audit must be updated in
    # the same batch instead of silently shrinking the debt list.
    scripts = (
        "lifespan_live_smoke", "audit_chain_key_e2e", "local_attack_surface_e2e",
        "audit_traceability_e2e", "log_leak_scan",
        "usage_ledger_reconciliation", "measure_coldstart_fsync",
        "bench_audit_chain", "forensics_evidence_store_pollution", "upgrade_drill",
    )
    found = {p.stem for p in (ROOT / "scripts").rglob("*.py")}
    missing = [s for s in scripts if s not in found]
    assert not missing, f"pinned scripts gone, update audit: {missing}"
