"""Orphan cluster35: prose strings, empty scans, malformed registries.

Cluster32/33/34 blanked comments and docstrings, but a prose string
literal naming a dead module (``NOTE = "formerly src.common.dead"``)
still counted as a reference.  Only a string that *is* a dotted path,
file path or ``module:attr`` entry point stays -- dynamic loading
names modules exactly that way.  Measured 2026-12-31 over the
integration tree: 643 of 8032 py corpus files change under blanking
and no module relies on a prose string alone (the one candidate is
referenced by relative imports).

Same batch, two fail-open faces: a typo'd ``--root`` scanned zero
modules and printed OK, and a malformed registry (non-mapping top
level, unhashable classification, non-string reason, broken YAML)
crashed with a traceback instead of the documented registry error.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail35", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_prose_strings_no_longer_mask(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/__init__.py": "",
        "src/common/dead_note.py": "VALUE = 1\n",
        "src/common/dead_fstring.py": "VALUE = 1\n",
        "src/common/dead_path.py": "VALUE = 1\n",
        "src/common/live.py": (
            'NOTE = "formerly src.common.dead_note, removed in 2025"\n'
            'MSG = f"see src.common.dead_fstring for history {1}"\n'
            'OLD = "(src/common/dead_path.py:186). Unset falls back"\n'
        ),
    })
    orphans, _ = guard.find_orphans(tmp_path)
    for name in ("dead_note", "dead_fstring", "dead_path"):
        assert f"src.common.{name}" in orphans, name


def test_exact_module_strings_still_reference(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/__init__.py": "",
        "src/common/dynamic.py": "VALUE = 1\n",
        "src/common/entry.py": "VALUE = 1\n",
        "src/common/by_path.py": "VALUE = 1\n",
        "src/common/loader.py": (
            'A = "src.common.dynamic"\n'
            'B = "src.common.entry:main"\n'
            'C = "src/common/by_path.py"\n'
        ),
    })
    orphans, _ = guard.find_orphans(tmp_path)
    for name in ("dynamic", "entry", "by_path"):
        assert f"src.common.{name}" not in orphans, name


def test_missing_root_is_not_a_green_scan(tmp_path):
    guard = _load_module()
    assert guard.main(["--root", str(tmp_path / "nope")]) == 2
    empty = tmp_path / "empty"
    empty.mkdir()
    assert guard.main(["--root", str(empty)]) == 2
    assert guard.main(["--root", str(empty), "--list"]) == 2


def test_malformed_registry_is_a_clean_error(tmp_path):
    guard = _load_module()
    cases = [
        "- justalist\n",
        "acknowledged: [unclosed\n",
        "acknowledged:\n  - module: src.lonely\n"
        "    classification: [tooling]\n    reason: staged\n",
        "acknowledged:\n  - module: src.lonely\n"
        "    classification: tooling\n    reason: 123\n",
    ]
    for body in cases:
        path = tmp_path / "orphan-registry.yaml"
        path.write_text(body, encoding="utf-8")
        with pytest.raises(SystemExit, match="ERROR"):
            guard.load_registry(path)
