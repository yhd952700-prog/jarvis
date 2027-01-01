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

Honesty boundaries pinned here too, all NOT_VERIFIED:
- backup_migration_e2e.py / backup_routes_diff_e2e.py drive the
  deleted account-tree contract (register/login/member scope);
  Actions run 53182121994 proved register/login 404 today. They
  stay out until re-aimed legacy12-style to single-user owner.
- backup_cross_version_e2e.py needs the 0.1.0 dist archive,
  which is not in the repo. Adding either without its re-aim /
  archive would turn the workflow red for a stale fixture, not
  a backup defect; removing a pin requires landing that work.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "backup-restore-e2e.yml"

SCRIPTS = (
    "scripts/ops/backup_restore_drill.py",
    "scripts/ops/db_migration_drill.py",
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
    # No silent-green escapes.
    assert "continue-on-error" not in workflow
    assert "|| true" not in workflow


def test_stale_faces_stay_named_not_verified():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    # Named in the header as uncovered, never run as steps.
    for name in ("backup_cross_version_e2e.py",
                 "backup_migration_e2e.py",
                 "backup_routes_diff_e2e.py"):
        assert name in workflow, name
        assert f"python scripts/acceptance/{name}" not in workflow, name
    # Ops drill seeds via the current local-session contract,
    # never the deleted register/login routes.
    drill = (ROOT / "scripts" / "ops"
             / "backup_restore_drill.py").read_text(encoding="utf-8")
    assert "/v1/auth/local-session" in drill
    assert "/v1/accounts/register" not in drill
    assert "/v1/auth/login" not in drill
    assert not (ROOT / "dist" / "installer" / "_archive").exists(), (
        "0.1.0 archive landed: wire backup_cross_version_e2e into "
        "backup-restore-e2e and drop this NOT_VERIFIED pin")


def test_acceptance_scripts_interpreter_and_kill_portability():
    # Linux Actions has no .venv/Scripts/python.exe and no
    # taskkill; Windows installed trees must keep both behaviours.
    for name in ("backup_migration_e2e.py",
                 "backup_routes_diff_e2e.py"):
        source = (ROOT / "scripts" / "acceptance" / name).read_text(
            encoding="utf-8")
        assert "_VENV_PY.exists() else Path(sys.executable)" in source, name
    migration = (ROOT / "scripts" / "acceptance"
                 / "backup_migration_e2e.py").read_text(encoding="utf-8")
    assert 'if sys.platform == "win32":' in migration
    assert '"taskkill"' in migration
    assert "self.proc.terminate()" in migration
