"""Orphan cluster33: trailing comments and docstrings must not mask.

Cluster32 dropped full-line comments, but prose one level in still
counted as a reference: a trailing comment (``x = 1  # formerly
src.common.dead``) and module/class/function docstring mentions all
masked a dead module.  Only prose is blanked -- a quoted dotted path
in real code stays, because dynamic loading names modules that way.
Measured 2026-12-31 over the integration tree (2170 modules, 9647
corpus files): zero modules relied on a trailing-comment/docstring
mention alone, so this exposes no false orphans on the current tree.
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail33", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_trailing_comment_and_docstring_no_longer_mask(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/dead.py": "VALUE = 1\n",
        "src/common/dead2.py": "VALUE = 1\n",
        "src/common/__init__.py": "",
        "src/ai/use.py": (
            '"""History: src.common.dead did this before the rewrite."""\n'
            "VALUE = 2  # formerly src.common.dead2\n"
            "\n"
            "class Helper:\n"
            '    """See src.common.dead for the old shape."""\n'
            "\n"
            "    def run(self):\n"
            '        """Delegates to src/common/dead.py historically."""\n'
            "        return VALUE\n"
        ),
        "src/ai/__init__.py": "",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.common.dead" in orphans
    assert "src.common.dead2" in orphans


def test_real_references_still_count(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/live.py": "VALUE = 1\n",
        "src/common/live2.py": "VALUE = 1\n",
        "src/common/live3.py": "VALUE = 1\n",
        "src/common/__init__.py": "",
        "src/ai/use.py": (
            "import importlib\n"
            'MOD = importlib.import_module("src.common.live")  # dynamic\n'
            'LABEL = "src.common.live2"  # exact module string; prose form stopped counting in cluster35\n'
            "from src.common import live3  # noqa: E402\n"
        ),
        "src/ai/__init__.py": "",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.common.live" not in orphans
    assert "src.common.live2" not in orphans
    assert "src.common.live3" not in orphans


def test_unparseable_file_stays_in_corpus(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/live.py": "VALUE = 1\n",
        "src/common/__init__.py": "",
        "src/ai/broken.py": "x = (  # src.common.live\n",
        "src/ai/__init__.py": "",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.common.live" not in orphans
