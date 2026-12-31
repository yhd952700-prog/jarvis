"""Orphan cluster16 guard: root-level .py files must have a real consumer.

query_audit_store.py (one-off probe hardcoding D:\\Jarvis-AI-OS\\audit_store.db)
and reconcile.py (print-only Hermes banner) sat at the repo root with zero
imports; their only reference was the CI flake8 file list, which kept them
looking maintained. A root .py must be named by the Dockerfile or
pyproject.toml (shipped/entry-point surface); being linted is not a use.
The flake8 F,E9 lines must also not name root files that no longer exist.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _root_py():
    return {p.name for p in ROOT.iterdir() if p.is_file() and p.suffix == ".py"}


def test_every_root_py_has_a_consumer():
    consumers = ""
    for name in ("Dockerfile", "pyproject.toml"):
        path = ROOT / name
        if path.is_file():
            consumers += path.read_text(encoding="utf-8", errors="ignore")
    orphans = sorted(n for n in _root_py() if n not in consumers)
    assert not orphans, f"root .py with no Dockerfile/pyproject consumer: {orphans}"


def test_ci_flake8_root_files_exist():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    lines = [ln for ln in ci.splitlines() if "flake8" in ln and "--select=F,E9" in ln]
    assert len(lines) == 2, f"expected 2 CI flake8 F,E9 lines, got {len(lines)}"
    root_py = _root_py()
    for line in lines:
        named = {t for t in re.findall(r"(?<![\w./-])([\w.-]+\.py)(?=\s)", line)}
        missing = sorted(named - root_py)
        assert not missing, f"CI flake8 names nonexistent root files: {missing}"
