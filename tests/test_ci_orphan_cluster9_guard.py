"""Orphan guard (ci-orphan-cluster9): Path(__file__).parent... / "lit" targets exist.

scripts/ops/rollback.py inserted ``Path(__file__).parent.parent / "src"``
(= scripts/src, never existed) into sys.path while importing nothing from
src -- a dead pointer left by an old layout. Pin every such literal chain in
the repo to a real file/dir so the next moved/deleted tree fails here first.
"""
from __future__ import annotations

import ast
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "node_modules", "__pycache__", "skills", "frontend",
             ".venv", "venv", ".tox"}
# Negative-assertion guards that name a deleted file on purpose.
EXEMPT = {
    ("tests/test_repay4_next56_capability_map_dead_guard.py", "tests/capability-map.md"),
}


def _dead_targets() -> set[tuple[str, str]]:
    dead: set[tuple[str, str]] = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if not name.endswith(".py"):
                continue
            path = Path(dirpath) / name
            text = path.read_text(encoding="utf-8", errors="replace")
            if "Path(__file__)" not in text:
                continue
            rel = path.relative_to(ROOT).as_posix()
            for node in ast.walk(ast.parse(text)):
                target = _literal_target(node, path)
                if target is not None and not (ROOT / target).exists():
                    dead.add((rel, target))
    return dead


def _literal_target(node: ast.AST, path: Path) -> str | None:
    # Match Path(__file__) (.parent)+ (/ "lit")+
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
        if not (isinstance(cur.right, ast.Constant) and isinstance(cur.right.value, str)):
            return None
        parts.append(cur.right.value)
        cur = cur.left
    if not parts:
        return None
    ups = 0
    while isinstance(cur, ast.Attribute) and cur.attr == "parent":
        ups += 1
        cur = cur.value
    if ups == 0:
        return None
    if not (
        isinstance(cur, ast.Call)
        and isinstance(cur.func, ast.Name)
        and cur.func.id == "Path"
        and len(cur.args) == 1
        and isinstance(cur.args[0], ast.Name)
        and cur.args[0].id == "__file__"
    ):
        return None
    if any("*" in p or "{" in p for p in parts):
        return None
    base = path.parent
    for _ in range(ups - 1):
        base = base.parent
    target = base.joinpath(*reversed(parts))
    try:
        return target.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return None


def test_file_parent_literal_targets_exist() -> None:
    dead = _dead_targets() - EXEMPT
    assert not dead, f"dead Path(__file__) literal targets: {sorted(dead)}"


def test_exemptions_still_needed() -> None:
    for rel, target in EXEMPT:
        assert (ROOT / rel).exists(), f"exempt file gone, drop exemption: {rel}"
        assert not (ROOT / target).exists(), f"exempt target back, drop exemption: {target}"
