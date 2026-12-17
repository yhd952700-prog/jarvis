#!/usr/bin/env python3
"""Guardrail: the frozen ``apps/console`` ("os" generation) console source must
stay deleted, and no build/packaging script may reference it again.

Why this exists
---------------
The shipped console dist (repo-root ``console/``) is the "wb" generation and
is canonical. ``apps/console/console`` was a frozen, never-validated "os"
generation; rebuilding the dist from it replaced the validated UI and killed
both theme overlays (see ``FRONTEND-CANON.md``). The os tree was deleted by
the FULLMARKS P2 consoleos line (2026-12-08); this gate makes the deletion
stick.

What it checks
--------------
1. ``apps/console`` must not exist on disk (directory or file).
2. The literal ``apps/console`` -- or the equivalent Path-segment form
   ``"apps" / "console"`` / ``apps\\console``, which evaded the literal
   check in six acceptance scripts until 2026-12-17 -- must not appear
   in any scanned code root:
   ``src/``, ``scripts/``, ``packaging/``, ``tests/``, ``installer/``,
   ``console-src/``, ``.github/``, plus ``Dockerfile`` and
   ``docker-compose*.yml`` at the repo root.
   A line is allowed only when it documents the deletion on that same line
   (contains ``已删除`` / ``DELETED`` / ``勿重建`` / ``do-not-rebuild`` /
   ``已随``) -- that is how the two relocated modules
   (``console-src/src/lib/preflightLogic.ts``,
   ``console-src/src/lib/uiCopyGate.ts``) cite their provenance.
   History may still mention the path in ``docs/`` and in git history; those
   are outside the scanned roots on purpose.

Exit code: 0 = clean; 1 = violation (prints every offending line).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO_ROOT = Path(__file__).resolve().parents[1]

#: Code roots scanned for the literal. ``docs/`` is deliberately absent:
#: historical records there may still name the deleted tree.
SCAN_DIRS = ("src", "scripts", "packaging", "tests", "installer", "console-src", ".github")
SCAN_FILES = ("Dockerfile",)
SCAN_GLOBS = ("docker-compose*.yml",)

#: Directory names skipped anywhere below a scan root.
SKIP_DIR_NAMES = {
    ".git",
    "node_modules",
    "dist",
    "__pycache__",
    ".venv",
    "docs",
    "console",
    "console-next",
}

#: File extensions that are never text-scanned.
SKIP_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".woff", ".woff2",
    ".ttf", ".otf", ".eot", ".zip", ".gz", ".tar", ".exe", ".dll", ".so",
    ".pyc", ".db", ".sqlite3",
}

NEEDLE = "apps/console"

#: Segment / backslash spellings of the same deleted path. The literal
#: check alone missed ``REPO / "apps" / "console" / "console"`` in six
#: scripts (a11y, console_dpr2, startup_reach_login, account_matrix,
#: butler_gateway, generate_pwa_icons), so those gates silently pointed
#: at a tree that no longer exists.
NEEDLE_RE = re.compile(
    r"""apps[/\\]console|["']apps["']\s*/\s*["']console["']"""
)

#: Same-line markers that turn a mention into a documented deletion note.
ALLOWED_MARKERS = ("已删除", "DELETED", "勿重建", "do-not-rebuild", "已随")

#: Ratchet register (2026-12-17, sup-gates): product/packaging files that
#: still spell the deleted tree in segment/backslash form. They are
#: outside the scripts/tests cleanup scope, so they are registered here
#: with their exact hit counts instead of silently passing: any *new*
#: file, or a count above the registered number, fails the gate.
#: Product line to retarget (console/ dist or console-src/ source) and
#: then delete the entry: desktop CONSOLE_DIST & friends point at a
#: nonexistent dist; selfupgrade's frontend gate is silently skipped
#: (``frontend.is_dir()`` is False); the installer ps1 joins a dead dir.
REGISTERED_SEGMENT_REFS = {
    "src/desktop/__init__.py": 1,
    "src/desktop/about.py": 1,
    "src/desktop/repair.py": 3,
    "src/desktop/service.py": 2,
    "src/selfupgrade/gates.py": 1,
    "src/selfupgrade/manifest.py": 1,
    "src/selfupgrade/staging.py": 2,
    "packaging/build_windows_installer.ps1": 1,
    "tests/selfupgrade/test_selfupgrade.py": 1,
}


def _is_text_file(path: Path) -> bool:
    if path.suffix.lower() in SKIP_SUFFIXES:
        return False
    return True


def _scan_files() -> list[Path]:
    files: list[Path] = []
    for dirname in SCAN_DIRS:
        base = REPO_ROOT / dirname
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            if any(part in SKIP_DIR_NAMES for part in path.relative_to(REPO_ROOT).parts):
                continue
            if not _is_text_file(path):
                continue
            files.append(path)
    for name in SCAN_FILES:
        path = REPO_ROOT / name
        if path.is_file():
            files.append(path)
    for pattern in SCAN_GLOBS:
        files.extend(sorted(REPO_ROOT.glob(pattern)))
    return files


def main() -> int:
    violations: list[str] = []
    self_path = Path(__file__).resolve()

    os_tree = REPO_ROOT / "apps" / "console"
    if os_tree.exists():
        violations.append(
            f"DELETED TREE PRESENT: {os_tree} exists "
            "(the frozen os-generation console source must stay deleted)"
        )

    registered_seen: dict[str, int] = {}
    for path in _scan_files():
        if path.resolve() == self_path:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="strict")
        except (OSError, UnicodeDecodeError):
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        for lineno, line in enumerate(text.splitlines(), start=1):
            if not NEEDLE_RE.search(line):
                continue
            if any(marker in line for marker in ALLOWED_MARKERS):
                continue
            if rel in REGISTERED_SEGMENT_REFS:
                registered_seen[rel] = registered_seen.get(rel, 0) + 1
                continue
            violations.append(f"{rel}:{lineno}: {line.strip()}")
    for rel, count in sorted(registered_seen.items()):
        allowed = REGISTERED_SEGMENT_REFS[rel]
        if count > allowed:
            violations.append(
                f"{rel}: {count} segment-form references exceed the "
                f"registered ratchet count {allowed}"
            )
    stale = sorted(set(REGISTERED_SEGMENT_REFS) - set(registered_seen))
    for rel in stale:
        violations.append(
            f"{rel}: registered ratchet entry is stale (no references "
            "left); delete it from REGISTERED_SEGMENT_REFS"
        )

    if violations:
        print("FAIL: os-generation console references found:", file=sys.stderr)
        for violation in violations:
            print(f"  {violation}", file=sys.stderr)
        print(
            "Fix: retarget the reference to console-src/ (source) or console/ "
            "(canonical dist), or delete it. Historical mentions belong in "
            "docs/ only.",
            file=sys.stderr,
        )
        return 1
    print("PASS: no apps/console tree, no apps/console references in scanned code.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
