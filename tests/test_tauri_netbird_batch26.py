"""Batch 26 guard: tauri + netbird desktop/mesh division.

tauri CLI 2.13.1 (Apache-2.0 OR MIT, Copyright (c) 2017 -
Present Tauri Apps Contributors) proven whole in Actions
POC (official init + no-bundle build) as desktop-shell
preset only -- pywebview stays sole shipped shell.
netbird client v0.86.1 (BSD-3-Clause, Copyright (c)
2022-2026 NetBird GmbH & AUTHORS) proven whole (official
client binary, status fail-closed); management/signal/
relay/combined are AGPLv3, server excluded. Entries
tauri-check / netbird-check status-only. Zero deletion
honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_tauri_single_exit_entry_and_preset():
    src = _read("src/common/tauri_status.py")
    assert '"pinned_version": "2.13.1"' in src
    assert "2017 - Present Tauri Apps" in src
    assert "pywebview stays sole shipped" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"tauri-check": _run_tauri_check' in gw
    assert '"tauri-check": (' in gw
    assert "name: pywebview" in _read("oss-registry.yaml")


def test_netbird_single_exit_entry_and_agpl_boundary():
    src = _read("src/common/netbird_status.py")
    assert '"pinned_version": "0.86.1"' in src
    assert "2022-2026 NetBird GmbH" in src
    assert "AGPLv3" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"netbird-check": _run_netbird_check' in gw
    assert '"netbird-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "c9a4aa27aaa67e0a01f0c2f09f9e6936256860a0c" in wf
    assert "npm ci --ignore-scripts --prefix packaging/ci-npm-tauri-cli" in wf
    manifest = _read("packaging/ci-npm-tauri-cli/package.json")
    assert '"@tauri-apps/cli": "2.13.1"' in manifest


def test_status_probes_never_run_binaries():
    for rel in ("src/common/tauri_status.py",
                "src/common/netbird_status.py"):
        src = _read(rel)
        assert "subprocess" not in src
        assert "shutil.which" in src


def test_batch27_seed_present():
    sched = _read("scripts/autonomous_scheduler.py")
    # QG seed correction: rclone loser/restic batch3 duplicate
    assert "winner batch 27: connect-apps/spec faces" in sched
    assert "google-workspace-cli + spec-kit" in sched
