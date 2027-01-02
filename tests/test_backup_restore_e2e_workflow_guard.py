"""Wiring guard: full backup/restore e2e Actions evidence.

database-7074d72ee0a9: census batch5/6 left "full backup e2e
NOT_VERIFIED local (light host)" because the acceptance trio and
ops drills only ran by hand. The backup-restore-e2e workflow runs
the current-contract faces on Actions (ops drill re-aimed to
loopback local-session, alembic matrix drill, CLI full-manager
Go-hash drill); this guard runs
everywhere (no gateway, no Go) and fails locally if a step, a
trigger path, or the hash-evidence line is deleted, so coverage
cannot silently stop again.

database-82e01f067e4a re-aimed backup_migration_e2e.py /
backup_routes_diff_e2e.py legacy12-style to the single-user
loopback local-session owner contract and wired both into the
workflow with restore-hash evidence lines; this guard pins that
wiring and the deleted-route negative checks in-script.

Honesty boundary still pinned NOT_VERIFIED:
- backup_cross_version_e2e.py needs the 0.1.0 dist archive,
  which is not in the repo. Adding it without the archive would
  turn the workflow red for a stale fixture, not a backup
  defect; removing the pin requires landing that work.

database-d43c8b7e0e27 re-aimed cli_backup_restore_e2e.py /
backup_scale_bench.py to the same owner contract (scale
unchanged: 1000 employees / 10000 memories / 200 documents,
300s thresholds as real checks) and wired both in with
CLI_RESTORE_HASH_EVIDENCE / SCALE_BENCH_EVIDENCE lines.

database-9c0298df9aba pinned disposition (2027-01-01): searched
repo history/tags/GitHub releases/local dist -- no 0.1.0 archive
and no buildable 0.1.0 source (history starts at the 2.0
snapshot, dist/ is gitignored and was never committed). Second
blocker: backup_migration_e2e.seed() now asserts register/login
404 and login() is loopback local-session, so even with the
archive the cross-version script cannot seed a real 0.1.0
gateway until its stage-1 contract is re-aimed. The disposition
test below pins both blockers, the runbook unlock checklist, and
the rule that wiring the face into the workflow without trigger
paths + a CROSS_VERSION_HASH_EVIDENCE line fails this guard --
no quiet re-attach, no fake green.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "backup-restore-e2e.yml"

SCRIPTS = (
    "scripts/ops/backup_restore_drill.py",
    "scripts/ops/db_migration_drill.py",
    "scripts/acceptance/backup_migration_e2e.py",
    "scripts/acceptance/backup_routes_diff_e2e.py",
    "scripts/acceptance/cli_backup_restore_e2e.py",
    "scripts/acceptance/backup_scale_bench.py",
)


def test_workflow_runs_current_contract_faces_with_hash_evidence():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    # Trigger paths: push + pull_request lists both name every
    # script face and the CLI backup surface they exercise.
    for script in SCRIPTS:
        assert workflow.count(f'"{script}"') == 2, script
        assert f"python {script}" in workflow, script
    assert workflow.count(
        '"tests/test_cli_backup_full_manager_actions.py"') == 2
    assert "tests/test_cli_backup_full_manager_actions.py" in workflow
    assert 'JARVIS_REQUIRE_GO_ENGINE: "1"' in workflow
    assert workflow.count('"src/cli/backup_commands.py"') == 2
    assert workflow.count('"src/common/file_hash.py"') == 2
    for surface in ("src/backup/backup_manager.py",
                    "src/gateway/account_backup.py",
                    "src/kernels/audit/durability.py",
                    # Scale-bench employee faces: identity
                    # judgement + roster list/import paths.
                    "src/common/profile_value.py",
                    "src/ai/employee.py",
                    "src/ai/employee_store.py",
                    "src/gateway/ai_management.py",
                    "src/common/restore_value.py"):
        assert workflow.count(f'"{surface}"') == 2, surface
    assert "workflow_dispatch:" in workflow
    # Go hash engine built and asserted (fail-closed path), pinned
    # Node for the gateway sidecar, locked deps incl. migrations.
    assert "go build -trimpath -o bin/jarvis-go-engine ." in workflow
    assert "test -x go-engine/bin/jarvis-go-engine" in workflow
    assert 'node-version: "24.24.0"' in workflow
    assert ("uv sync --frozen --no-dev --extra tests "
            "--extra migrations") in workflow
    # Restore hash evidence line must land in the run log.
    assert "RESTORE_HASH_EVIDENCE" in workflow
    assert "archive_checksum=" in workflow
    assert "attachment_sha256=" in workflow
    assert "ACCEPTANCE_RESTORE_HASH_EVIDENCE" in workflow
    assert "ROUTES_DIFF_HASH_EVIDENCE" in workflow
    assert "CLI_RESTORE_HASH_EVIDENCE" in workflow
    assert "SCALE_BENCH_EVIDENCE" in workflow
    # No silent-green escapes.
    assert "continue-on-error" not in workflow
    assert "|| true" not in workflow


def test_stale_faces_stay_named_not_verified():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    # Cross-version named in the header as uncovered, never run.
    assert "backup_cross_version_e2e.py" in workflow
    assert ("python scripts/acceptance/backup_cross_version_e2e.py"
            not in workflow)
    # Ops drill seeds via the current local-session contract,
    # never the deleted register/login routes.
    drill = (ROOT / "scripts" / "ops"
             / "backup_restore_drill.py").read_text(encoding="utf-8")
    assert "/v1/auth/local-session" in drill
    assert "/v1/accounts/register" not in drill
    assert "/v1/auth/login" not in drill
    # Acceptance faces seed via local-session owner; deleted
    # register/login appear only as 404 negative checks in the
    # migration seed, never as seeding calls.
    migration = (ROOT / "scripts" / "acceptance"
                 / "backup_migration_e2e.py").read_text(encoding="utf-8")
    assert "/v1/auth/local-session" in migration
    assert 'status == 404' in migration
    assert "PASSWORDS" not in migration
    routes = (ROOT / "scripts" / "acceptance"
              / "backup_routes_diff_e2e.py").read_text(encoding="utf-8")
    assert "base.local_session" in routes
    assert "base.login" not in routes
    # CLI restore + scale faces: owner contract, key material
    # never travels, scale numbers not shrunk to pass.
    cli = (ROOT / "scripts" / "acceptance"
           / "cli_backup_restore_e2e.py").read_text(encoding="utf-8")
    assert "base.local_session" in cli
    assert "needs_reentry" in cli
    assert "CLI_RESTORE_HASH_EVIDENCE" in cli
    scale = (ROOT / "scripts" / "acceptance"
             / "backup_scale_bench.py").read_text(encoding="utf-8")
    assert "e2e.local_session" in scale
    assert 'status == 404' in scale
    assert "N_EMPLOYEES = 1000" in scale
    assert "N_MEMORIES = 10_000" in scale
    assert "N_DOCUMENTS = 200" in scale
    assert "SCALE_BENCH_EVIDENCE" in scale
    assert not (ROOT / "dist" / "installer" / "_archive").exists(), (
        "0.1.0 archive landed: wire backup_cross_version_e2e into "
        "backup-restore-e2e and drop this NOT_VERIFIED pin")


def test_acceptance_scripts_interpreter_and_kill_portability():
    # Linux Actions has no .venv/Scripts/python.exe and no
    # taskkill; Windows installed trees must keep both behaviours.
    for name in ("backup_migration_e2e.py",
                 "backup_routes_diff_e2e.py",
                 "cli_backup_restore_e2e.py"):
        source = (ROOT / "scripts" / "acceptance" / name).read_text(
            encoding="utf-8")
        assert "_VENV_PY.exists() else Path(sys.executable)" in source, name
    migration = (ROOT / "scripts" / "acceptance"
                 / "backup_migration_e2e.py").read_text(encoding="utf-8")
    assert 'if sys.platform == "win32":' in migration
    assert '"taskkill"' in migration
    assert "self.proc.terminate()" in migration


ARCHIVE_REL = (
    "dist/installer/_archive/20261107-mixed-0.1.0-and-0.1.1/"
    "jarvis-0.1.0.zip")


def test_cross_version_pinned_disposition():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    runbook = (ROOT / "docs"
               / "backup-restore-runbook.md").read_text(
                   encoding="utf-8")
    script = (ROOT / "scripts" / "acceptance"
              / "backup_cross_version_e2e.py").read_text(
                  encoding="utf-8")
    # The script's archive path stays the pinned one; silently
    # repointing it at some other zip is not an unlock.
    for fragment in ('"dist"', '"installer"', '"_archive"',
                     '"20261107-mixed-0.1.0-and-0.1.1"',
                     '"jarvis-0.1.0.zip"'):
        assert fragment in script, fragment
    archive_present = (ROOT / ARCHIVE_REL).is_file()
    wired = ("python scripts/acceptance/"
             "backup_cross_version_e2e.py") in workflow
    if archive_present or wired:
        # Unlock is all-or-nothing: archive landed AND workflow
        # runs it AND both trigger lists name it AND the run log
        # carries hash evidence. Partial wiring fails here.
        assert archive_present and wired, (
            "cross-version unlock incomplete: archive_present="
            f"{archive_present} wired={wired}; see runbook "
            "unlock checklist")
        assert workflow.count(
            '"scripts/acceptance/'
            'backup_cross_version_e2e.py"') == 2
        assert "CROSS_VERSION_HASH_EVIDENCE" in workflow
    else:
        # Pinned disposition: named NOT_VERIFIED in workflow
        # header and runbook, with both blockers and the unlock
        # checklist written down -- not silently dropped.
        assert "NOT covered" in workflow
        assert "backup_cross_version_e2e.py" in workflow
        for marker in ("cross-version 处置", "解锁条件",
                       "sha256", "seed()", "local-session",
                       "CROSS_VERSION_HASH_EVIDENCE",
                       "NOT_VERIFIED"):
            assert marker in runbook, marker
        # A pinned disposition must carry a dated unlock recheck
        # with fresh archive/tags/releases counts -- the 2027-01-01
        # claim alone must not sit unverified forever
        # (database-5cfe6e0de1a1 recheck, 2027-01-02, 0/4 met).
        for marker in ("解锁复查", "远端 tags 为 0",
                       "GitHub Releases 为 0", "0/4 齐",
                       "fail-closed"):
            assert marker in runbook, marker
