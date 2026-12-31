"""Orphan cluster27: short-name collision must not mask dead modules.

``scripts/verify_no_undocumented_orphans.py`` counted any
``from .models import X`` (in any package) as a reference to every
``src.*.models`` module, so ``src.tasks.models`` and
``src.integrations.models`` -- zero consumers anywhere -- passed the
guardrails orphan gate for months.  Both are deleted; the detector now
only trusts the short-name heuristic when the short name is unique among
src/ modules, and treats ``__main__`` as the entry point it is.
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"

DELETED = ("src/tasks/models.py", "src/integrations/models.py")


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail27", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_deleted_masked_orphans_stay_deleted():
    present = [rel for rel in DELETED if (ROOT / rel).exists()]
    assert present == [], f"masked orphans regrew: {present}"


def test_generic_short_name_collision_no_longer_masks(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        # Dead module: generic leaf name, zero consumers.
        "src/tasks/models.py": "class WorkflowTask:\n    pass\n",
        # Live namesake in another package, referenced relatively.
        "src/ai/models.py": "class Live:\n    pass\n",
        "src/ai/use.py": "from .models import Live\n",
        "src/ai/__init__.py": "",
        "src/tasks/__init__.py": "",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.tasks.models" in orphans
    assert "src.ai.models" not in orphans


def test_unique_short_name_still_counts(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/counter_value.py": "def judge(x):\n    return x\n",
        "src/common/__init__.py": "",
        "src/ai/use.py": "from src.common import counter_value as _cv\n",
        "src/ai/__init__.py": "",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.common.counter_value" not in orphans


def test_main_entry_point_not_orphan(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/cli/__main__.py": "def main():\n    pass\n",
        "src/cli/__init__.py": "",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.cli.__main__" not in orphans
