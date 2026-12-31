"""Orphan cluster31: unique-leaf short-name heuristic must not mask.

Cluster27 stopped trusting the short-name heuristic for generic leaves
(``models`` colliding across packages), but a leaf unique among ``src/``
was still trusted anywhere after ``from``/``import`` -- so an attribute
import (``from other import counter_value``), another package's
same-named submodule (``import other.counter_value``) or a bare stdlib
import (``import calendar``) masked a dead module: unique among ``src/``
is not unique in the world.  The heuristic is retired; genuine
parent-package imports are expanded exactly instead, which also catches
the second name in ``from src.common import thing, counter_value`` and
parenthesised lists that the old search missed.  Measured 2026-12-30
over the py corpus (2170 modules, 7979 files): zero modules relied on
the heuristic alone.
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail31", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_attribute_and_namesake_imports_no_longer_mask(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        # Dead modules with leaves unique among src/.
        "src/common/counter_value.py": "def judge(x):\n    return x\n",
        "src/ai/calendar.py": "VALUE = 1\n",
        "src/common/__init__.py": "",
        "src/ai/__init__.py": "",
        # Attribute import, other package's submodule, bare stdlib
        # import: none of these reference the dead modules above.
        "src/ai/use.py": (
            "from other import counter_value\n"
            "import other.counter_value\n"
            "import calendar\n"
        ),
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.common.counter_value" in orphans
    assert "src.ai.calendar" in orphans


def test_absolute_parent_import_counts_including_second_name(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/counter_value.py": "def judge(x):\n    return x\n",
        "src/ai/live.py": "VALUE = 1\n",
        "src/common/__init__.py": "",
        "src/ai/__init__.py": "",
        # Second name in the list and a parenthesised list: both were
        # invisible to the old short-name search.
        "src/ai/use.py": (
            "from src.common import thing, counter_value\n"
            "from src.ai import (\n"
            "    helper,\n"
            "    live,\n"
            ")\n"
        ),
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.common.counter_value" not in orphans
    assert "src.ai.live" not in orphans


def test_relative_import_still_counts(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/ai/sibling.py": "VALUE = 1\n",
        "src/ai/__init__.py": "",
        "src/ai/use.py": "from . import sibling\n",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.ai.sibling" not in orphans
