"""Orphan cluster37: unquoted config plain-scalar prose no longer masks.

Cluster36 blanked quoted prose, but the same sentence as a YAML plain
scalar still counted as a reference: an alert ``description:`` block
(``track_task_execution() in src/ai/goal_task_graph.py.``), an
oss-ecosystem capability note (``- src/.../base.py (new)``) and a
semgrep ``message:`` naming a module all masked whatever they named.
Only the module token is blanked, only in config suffixes
(yml/yaml/ini/cfg/conf/properties/service); exact values, ``-m`` /
import forms and command lines stay, because entry points and
launchers name modules exactly that way.  Measured 2026-12-31 over
the integration tree config corpus: 17 prose tokens blanked, 747
kept, every module named by a blanked token referenced from Python.
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail37", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_plain_scalar_prose_no_longer_masks(tmp_path):
    guard = _load_module()
    dead = [
        "dead_note", "dead_block", "dead_list", "dead_file",
        "dead_message", "dead_ini", "dead_entry_prose",
    ]
    files = {"src/common/__init__.py": ""}
    for name in dead:
        files[f"src/common/{name}.py"] = "VALUE = 1\n"
    files.update({
        "config/app.yaml":
            "notes: formerly src.common.dead_note, removed in 2025\n"
            "description: |\n"
            "  track_task() in src/common/dead_block.py.\n"
            "items:\n"
            "  - src/common/dead_list.py (new)\n"
            "  - file: src/common/dead_file.py (run)\n"
            "message: kernel must not import src.common.dead_message here\n"
            "see: the src.common.dead_entry_prose:app entry point\n",
        "config/app.ini":
            "[app]\ndescription=Formerly src.common.dead_ini service\n",
    })
    _mk_repo(tmp_path, files)
    orphans, _ = guard.find_orphans(tmp_path)
    for name in dead:
        assert f"src.common.{name}" in orphans, name


def test_exact_and_command_plain_scalars_still_reference(tmp_path):
    guard = _load_module()
    live = [
        "live_class", "live_list", "live_dash_m", "live_entry",
        "live_import", "live_from", "live_flag", "live_env",
        "live_flow", "live_ini", "live_quoted",
    ]
    files = {"src/common/__init__.py": ""}
    for name in live:
        files[f"src/common/{name}.py"] = "VALUE = 1\n"
    files.update({
        "config/app.yaml":
            "class: src.common.live_class.Handler\n"
            "items:\n"
            "  - src.common.live_list\n"
            "run: python -m src.common.live_dash_m\n"
            "command: uvicorn src.common.live_entry:app --port 8000\n"
            "pattern: import src.common.live_import\n"
            "check: from src.common.live_from import thing\n"
            "args: --module src.common.live_flag\n"
            "env: MODULE=src.common.live_env\n"
            "flow: [src.common.live_flow]\n"
            'quoted: "python -m src.common.live_quoted"\n',
        "config/app.ini":
            "[app]\nhandler=src.common.live_ini\n",
    })
    _mk_repo(tmp_path, files)
    orphans, _ = guard.find_orphans(tmp_path)
    for name in live:
        assert f"src.common.{name}" not in orphans, name
