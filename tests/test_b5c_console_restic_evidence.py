"""B5 shard C guards: console ten-check remainder + B09 restic de-guarded
preconditions (2026-12-23).

Real gaps closed here, old trees NOT deleted (ten checks not all green):
- legacy console observation was process-memory only: a restart reset
  both the hit counters and the 30-day window, so zero-hit evidence
  could never accumulate and pre-restart hits were forgotten. The
  ledger now persists (explicit env file, else JARVIS_DATA_DIR) and
  the deletion gate only reports ready on durable evidence.
- a corrupt/unreadable ledger must fail closed, never read as zero.
- scripts/b5_console_restic_evidence.py automates the ten-check +
  B09 de-guarded checklist from real probes and validated external
  evidence files; blocked stays blocked, nothing is fabricated.
- restic surface parity: PAYLOAD-CONTENT.md and smoke_payload must
  cover runtime-restic like every other payload surface.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LEDGER_ENV = "JARVIS_LEGACY_CONSOLE_OBSERVATION_FILE"


def _bundles(tmp_path: Path):
    console_dir = tmp_path / "console"
    console_dir.mkdir(exist_ok=True)
    (console_dir / "index.html").write_text("<html>legacy</html>")
    ui2_dir = tmp_path / "ui2"
    ui2_dir.mkdir(exist_ok=True)
    (ui2_dir / "index.html").write_text("<html>ui2</html>")
    return console_dir, ui2_dir


def _mount(tmp_path: Path):
    pytest.importorskip("fastapi")
    from fastapi import FastAPI

    from src.gateway.console_static import mount_console

    console_dir, ui2_dir = _bundles(tmp_path)
    app = FastAPI()
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    return app


def test_observation_ledger_survives_restart(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from src.gateway.console_static import legacy_console_observation

    ledger = tmp_path / "obs" / "legacy.json"
    monkeypatch.setenv(LEDGER_ENV, str(ledger))
    app1 = _mount(tmp_path)
    with TestClient(app1, raise_server_exceptions=False) as client:
        assert client.get("/console/").status_code == 200
        assert client.post("/console/x").status_code == 404
    obs1 = legacy_console_observation(app1)
    assert obs1["prefix_hits"] == 2
    assert obs1["observation_persisted"] is True
    assert ledger.is_file()

    # Simulated restart: brand-new app, same ledger file.
    app2 = _mount(tmp_path)
    obs2 = legacy_console_observation(app2)
    assert obs2["prefix_hits"] == 2, "hits forgotten across restart"
    assert obs2["observation_started_at"] == obs1["observation_started_at"]
    assert obs2["deletion_gate"]["status"] == "blocked_hits"
    assert obs2["last_hit_surface"] == "prefix"


def test_corrupt_ledger_fails_closed_not_zero(tmp_path, monkeypatch):
    from src.gateway.console_static import legacy_console_observation

    ledger = tmp_path / "legacy.json"
    ledger.write_text("{not json", encoding="utf-8")
    monkeypatch.setenv(LEDGER_ENV, str(ledger))
    app = _mount(tmp_path)
    obs = legacy_console_observation(app)
    assert obs["observation_persisted"] is False
    assert obs["deletion_gate"]["ready"] is False
    assert "observation_ledger_unreadable" in obs["deletion_gate"]["reasons"]


def test_gate_ready_requires_durable_ledger(tmp_path, monkeypatch):
    from src.gateway.console_static import (
        LEGACY_OBSERVATION_MIN_WINDOW_S,
        legacy_console_observation,
    )

    # In-memory only: even a full window of zero hits is not durable
    # evidence (a restart would have erased any hits).
    monkeypatch.delenv(LEDGER_ENV, raising=False)
    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    app = _mount(tmp_path)
    app.state.legacy_console_observation_started_at = (
        time.time() - LEGACY_OBSERVATION_MIN_WINDOW_S - 60)
    obs = legacy_console_observation(app)
    assert obs["observation_persisted"] is False
    assert obs["deletion_gate"]["ready"] is False
    assert "observation_not_persisted" in obs["deletion_gate"]["reasons"]

    # Durable ledger with an old start and zero hits: ready.
    ledger = tmp_path / "legacy.json"
    ledger.write_text(json.dumps({
        "schema_version": 1,
        "observation_started_at": (
            time.time() - LEGACY_OBSERVATION_MIN_WINDOW_S - 60),
        "prefix_hits": 0, "root_fallback_hits": 0,
        "internal_hits": 0, "external_hits": 0,
        "client_versions": {},
    }), encoding="utf-8")
    monkeypatch.setenv(LEDGER_ENV, str(ledger))
    app2 = _mount(tmp_path)
    obs2 = legacy_console_observation(app2)
    assert obs2["observation_persisted"] is True
    assert obs2["deletion_gate"]["ready"] is True


def _run_evidence(*args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "b5_console_restic_evidence.py"),
         "--root", str(ROOT), *args],
        capture_output=True, text=True, timeout=120)
    return proc.returncode, json.loads(proc.stdout)


def test_evidence_checklist_blocked_by_default_honest_counts():
    code, report = _run_evidence()
    assert code == 2, report
    console = report["console_b19_b20"]
    assert console["deletion_ready"] is False
    # Old trees still tracked: counted from the real tree, not assumed.
    assert console["counts"]["console_files"] >= 0
    checks = {c["id"]: c["status"] for c in console["ten_checks"]}
    assert len(checks) == 10
    # No external evidence supplied: observation + old-package checks
    # must stay blocked, never fabricated green.
    assert checks["dynamic_routing_observation"] == "blocked"
    assert checks["external_compat_old_package"] == "blocked"
    restic = report["restic_b09"]
    assert restic["de_guarded_ready"] is False
    assert restic["formal_package_built"] is False
    assert restic["pinned_version"] == "0.20.0"


def test_evidence_intake_rejects_wrong_commit_and_stale(tmp_path):
    head = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        capture_output=True, text=True).stdout.strip()
    bad = tmp_path / "old_package.json"
    bad.write_text(json.dumps({
        "kind": "old_package_upgrade_smoke", "commit": "0" * 40,
        "recorded_at": time.time(), "result": "pass",
        "detail": "fabricated wrong commit",
    }), encoding="utf-8")
    code, report = _run_evidence("--evidence", str(bad))
    assert code == 2
    checks = {c["id"]: c for c in report["console_b19_b20"]["ten_checks"]}
    assert checks["external_compat_old_package"]["status"] == "blocked"
    assert "commit_mismatch" in checks["external_compat_old_package"]["reasons"]

    good = tmp_path / "old_package2.json"
    good.write_text(json.dumps({
        "kind": "old_package_upgrade_smoke", "commit": head,
        "recorded_at": time.time(), "result": "pass",
        "detail": "old package upgraded on CI windows runner",
    }), encoding="utf-8")
    code, report = _run_evidence("--evidence", str(good))
    checks = {c["id"]: c for c in report["console_b19_b20"]["ten_checks"]}
    assert checks["external_compat_old_package"]["status"] == "pass"
    # Still not deletion-ready: observation evidence missing.
    assert report["console_b19_b20"]["deletion_ready"] is False


def test_restic_surfaces_cover_payload_content_and_smoke():
    payload_doc = (ROOT / "packaging" / "PAYLOAD-CONTENT.md").read_text(
        encoding="utf-8", errors="ignore")
    assert "runtime-restic" in payload_doc
    assert "restic" in payload_doc.lower()
    smoke = (ROOT / "packaging" / "smoke_payload.py").read_text(
        encoding="utf-8", errors="ignore")
    assert "_restic_check" in smoke
    assert "runtime-restic" in smoke
