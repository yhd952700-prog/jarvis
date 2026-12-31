"""Lint cluster6 guard: CI flake8 F,E9 must cover every top-level .py entry.

Cluster5 wired tests/scripts into CI, but plugins/examples/solutions and
every other top-level Python tree stayed unscanned (456 F errors, including
10 undefined names). This guard fails when a top-level directory or file
containing .py is missing from either CI flake8 F,E9 line, so a new tree
cannot silently grow outside the gate again.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", "__pycache__", ".venv", "node_modules", "build", "dist"}


def _top_level_py_entries():
    entries = set()
    for child in ROOT.iterdir():
        if child.name in SKIP or child.name.startswith("."):
            continue
        if child.is_file() and child.suffix == ".py":
            entries.add(child.name)
        elif child.is_dir() and any(child.rglob("*.py")):
            entries.add(child.name + "/")
    return entries


def _ci_flake8_fe9_lines():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    return [ln for ln in ci.splitlines() if "flake8" in ln and "--select=F,E9" in ln]


def test_ci_flake8_fe9_covers_every_top_level_py_entry():
    lines = _ci_flake8_fe9_lines()
    assert len(lines) == 2, f"expected 2 CI flake8 F,E9 lines, got {len(lines)}"
    entries = _top_level_py_entries()
    assert "src/" in entries and "tests/" in entries  # sanity: real tree
    for line in lines:
        covered = set(re.findall(r"(?<![\w./-])([\w.-]+/?)(?=\s)", line))
        missing = sorted(e for e in entries - {"src/"} if e not in covered)
        assert not missing, f"CI flake8 F,E9 line misses top-level .py entries: {missing}"


def test_src_keeps_full_flake8_gate():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    full = [ln for ln in ci.splitlines()
            if re.search(r'flake8"?\s+src/', ln)
            and "--select=E,F,W" in ln]
    assert len(full) == 2, f"expected 2 full src flake8 lines, got {len(full)}"
