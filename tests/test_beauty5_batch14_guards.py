"""Beauty5 batch14 guard: fixed-name rebuild + dual-end re-shoot.

Batch14 rebuilt the fixed name from integration 74f742235 and
re-shot desktop+mobile (fullreg crawl both, skip-sweep): desktop
20 states unique 238 nav 24/24, mobile unique 230 nav 26/26,
errors 0, overflow 0, navfail [], baseline delta 0 both ends
(enum-3 baseline from batch12/13). The rebuild is byte-identical
to the batch10 fixed name (9,261,754B, md5 9dd0ecf1) because no
ui2-clean/frontend/ui2-workbench source changed since batch10;
shape unchanged, empty states re-inspected both ends. Pin build
determinism and the source-sha stamp so a stale or nondeterministic
single file cannot ship silently.
"""
from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLEAN = ROOT / "ui2-clean"


def _build(dest: pathlib.Path) -> bytes:
    proc = subprocess.run(
        [sys.executable, str(CLEAN / "build-standalone.py"), str(dest)],
        capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return dest.read_bytes()


def test_standalone_rebuild_is_deterministic(tmp_path):
    first = _build(tmp_path / "a.html")
    second = _build(tmp_path / "b.html")
    assert first == second
    assert len(first) > 9_000_000


def test_standalone_source_sha_stamp_matches_index(tmp_path):
    text = _build(tmp_path / "a.html").decode("utf-8")
    sha = hashlib.sha256(
        (CLEAN / "index.html").read_bytes()).hexdigest()
    assert f"standalone workbench; source sha256 {sha}" in text


def test_dual_end_baseline_surfaces_present():
    # Surfaces the batch14 crawl baseline requires on both ends.
    index = (CLEAN / "index.html").read_text(
        encoding="utf-8", errors="ignore")
    for surface in ("连接本机后端", "派任务", "日历"):
        assert surface in index
