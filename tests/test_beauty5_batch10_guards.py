"""Beauty5 batch10 guard: fixed-name standalone rebuild freshness.

Batch8 fixed-name (ee5e0f57) predated the ci-fix index/en-dict
advance and batch9 drift guard; batch10 rebuilt it (9dd0ecf1) and
re-shot desktop+mobile (labels 363/352, nav full, 0 errors).
Pin the standalone build contract so a stale or partial single
file cannot ship silently: building from current source must
embed the standalone marker, boot mount, and every lazy chunk.
"""
from __future__ import annotations

import importlib.util
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLEAN = ROOT / "ui2-clean"


def _build(tmp_path: pathlib.Path) -> str:
    out = tmp_path / "standalone.html"
    proc = subprocess.run(
        [sys.executable, str(CLEAN / "build-standalone.py"), str(out)],
        capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return out.read_text(encoding="utf-8")


def test_standalone_build_embeds_marker_boot_and_lazy(tmp_path):
    text = _build(tmp_path)
    assert "window.__JARVIS_STANDALONE__=true" in text
    assert "window.__JARVIS_BOOT_MOUNT__" in text
    assert "window.__JARVIS_LAZY__" in text
    spec = importlib.util.spec_from_file_location(
        "build_standalone", CLEAN / "build-standalone.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for chunk in module.LAZY_CHUNKS:
        assert chunk in text, f"lazy chunk not embedded: {chunk}"
    # Single file must carry the islands, not reference neighbours.
    assert len(text.encode("utf-8")) > 9_000_000


def test_standalone_source_index_is_current_mirror():
    # The fixed name is built from ui2-clean/index.html; it must be
    # the same bytes as the runtime copy or the rebuild is stale.
    assert (CLEAN / "index.html").read_bytes() == \
        (ROOT / "ui2-workbench" / "index.html").read_bytes()
