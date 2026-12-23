"""B5 continue guards (2026-12-23): B23 launcher pin + B23/B28 recount.

B23 main table already lives in the Model Hub DB, but the installed
launcher still pinned JARVIS_MODEL_CONFIG_DB to the legacy
data/model_registry.sqlite3 file, which is an explicit override that
bypasses the Hub default and skips legacy migration. The launcher must
pin only the legacy file as migration source; the Hub DB resolves
under JARVIS_DATA_DIR. B28 old routes are deleted and B23 storage is
single-Hub, so both recount rows move B->C (legacy migration is
load-bearing, not a second authority); remaining B = B15/B19/B20.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _launcher():
    spec = importlib.util.spec_from_file_location(
        "launch_installed_b5", ROOT / "scripts" / "launch_installed.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_launcher_pins_legacy_only_not_model_config_db(tmp_path):
    env = _launcher().data_path_env(tmp_path)
    assert "JARVIS_MODEL_CONFIG_DB" not in env
    assert env["JARVIS_MODEL_CONFIG_LEGACY_DB"] == (
        tmp_path / "data" / "model_registry.sqlite3")
    assert env["JARVIS_DATA_DIR"] == tmp_path


def test_recount_b23_b28_c_remaining_b3():
    doc = (ROOT / "docs" / "GOVERNANCE-102-SURFACE-RECOUNT-20261221.md"
           ).read_text(encoding="utf-8")
    assert "A57/B3/C42=102" in doc
    for face in ("B23", "B28"):
        row = next(l for l in doc.splitlines()
                   if l.startswith(f"| {face} |"))
        assert "| C |" in row, row
    assert "剩余 B3 = B15/B19/B20" in doc
