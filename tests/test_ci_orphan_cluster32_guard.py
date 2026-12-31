"""Orphan cluster32: comments must neither mask nor hide references.

Full-line comments naming a dead module (``# formerly src.common.dead``;
489 such lines in the py corpus) counted as references and masked the
orphan -- the same reason root registries stay out of the corpus.
The opposite direction was also broken: a trailing comment polluted
the last imported name (``from src.desktop import tray  # noqa: E402``
produced target ``src.desktop.tray  # noqa: E402``; 607 from-import
lines in the tree carry a comment), a comment inside a parenthesised
list polluted the next name, and backslash continuations hid names --
genuine references read as orphans.  A module referenced only from a
nested ``tests`` tree (``release-lock/tests/...``) also read "prod"
instead of the test-only signal.
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail32", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_comment_mention_no_longer_masks(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/dead.py": "VALUE = 1\n",
        "src/common/__init__.py": "",
        "src/ai/use.py": (
            "# formerly src.common.dead, removed in the rewrite\n"
            "    # see src/common/dead.py for history\n"
            "VALUE = 2\n"
        ),
        "config/app.ini": "; was src.common.dead\n[app]\n",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.common.dead" in orphans


def test_trailing_comment_import_still_counts(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/desktop/tray.py": "VALUE = 1\n",
        "src/desktop/__init__.py": "",
        "src/ai/live.py": "VALUE = 1\n",
        "src/ai/__init__.py": "",
        "src/common/thing.py": "VALUE = 1\n",
        "src/common/__init__.py": "",
        "src/ai/use.py": (
            "from src.desktop import tray  # noqa: E402\n"
            "from src.ai import (  # noqa: E402\n"
            "    helper,  # the helper\n"
            "    live,\n"
            ")\n"
            "from src.common import \\\n"
            "    thing\n"
        ),
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.desktop.tray" not in orphans
    assert "src.ai.live" not in orphans
    assert "src.common.thing" not in orphans


def test_nested_tests_tree_is_test_only(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/only_tested.py": "VALUE = 1\n",
        "src/common/__init__.py": "",
        "release-lock/tests/test_consistency.py": (
            "from src.common import only_tested  # noqa: E402\n"
        ),
    })
    orphans, test_only = guard.find_orphans(tmp_path)
    assert "src.common.only_tested" not in orphans
    assert "src.common.only_tested" in test_only
