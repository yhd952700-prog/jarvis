"""Orphan guard (ci-orphan-cluster11): no zero-byte placeholder files.

.changes/PR_BODY.md and .changes/push_create_pr.sh were both 0 bytes --
an empty placeholder directory kept alive only by a ScanCode matrix
target and a .dockerignore line. Pin: every tracked file has content
(__init__.py package markers excepted), and every ScanCode matrix
target exists, so the next emptied-out tree fails here first instead
of being scanned/ignored forever.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv"}


def _zero_byte_files() -> set[str]:
    empty: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name == "__init__.py":
                continue
            path = Path(dirpath) / name
            if path.stat().st_size == 0:
                empty.add(path.relative_to(ROOT).as_posix())
    return empty


def test_no_zero_byte_files() -> None:
    empty = _zero_byte_files()
    assert not empty, f"zero-byte placeholder files: {sorted(empty)}"


def test_scancode_targets_exist() -> None:
    workflow = (ROOT / ".github/workflows/scancode.yml").read_text(encoding="utf-8")
    targets: set[str] = set()
    for line in re.findall(r'targets:\s*"([^"]+)"', workflow):
        targets.update(t for t in line.split() if t != "__ROOT_FILES__")
    assert targets, "no scancode targets parsed"
    # Glob tokens (click-audit-* etc.) resolve in the shell;
    # a glob matching nothing is the missing case.
    missing = sorted(
        t for t in targets
        if not (ROOT / t).exists() and not list(ROOT.glob(t)))
    assert not missing, f"scancode targets missing: {missing}"
