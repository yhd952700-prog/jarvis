"""Closure guard: patrol direct deps must reach requirements.txt.

Root cause 2026-12-29: patrol libraries entered pyproject but not
uv.lock metadata / requirements.txt, CI collection collapsed.
xxhash was the last leak; this guard pins the whole patrol set.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATROL = [
    "humanize", "rapidfuzz", "ftfy", "natsort", "pathvalidate",
    "holidays", "pytimeparse2", "babel", "parse", "send2trash",
    "flashtext", "pypinyin", "python-slugify", "inflect",
    "sortedcontainers", "intervaltree", "glom", "pint", "deepdiff",
    "astral", "zstandard", "msgpack", "xxhash",
]


def _norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def test_patrol_deps_in_requirements():
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    present = {_norm(m.group(1)) for m in re.finditer(r"^([A-Za-z0-9_.-]+)==", req, re.M)}
    missing = [n for n in PATROL if _norm(n) not in present]
    assert not missing, f"patrol deps missing from requirements.txt: {missing}"


def test_patrol_deps_in_pyproject():
    proj = (ROOT / "pyproject.toml").read_text(encoding="utf-8").lower()
    missing = [n for n in PATROL if f'"{n}' not in proj and f'"{n.replace("-", "_")}' not in proj]
    assert not missing, f"patrol deps missing from pyproject.toml: {missing}"
