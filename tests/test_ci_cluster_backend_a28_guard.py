"""A28 guard: iteration-form line reads must not materialise giant lines.

A27 capped readline/readlines; the sibling form ``for line in fh``
still reads a whole (possibly gzip-bomb / corrupt) line into memory
before any cap check, and reminder outbox scanning crashed on a
non-dict JSON line.  Network history (16 MiB file pre-cap) and
/proc/meminfo (kernel-bounded) are the reviewed exceptions.
"""
import ast
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXED = [
    "src/common/anchor_value.py",
    "src/gateway/ai_management.py",
    "src/gateway/task_ledger.py",
    "src/tasks/reminder_notify.py",
]
# Reviewed exceptions: bounded before iteration.
ALLOW = {
    "src/kernels/network/__init__.py",  # 16 MiB st_size pre-cap
    "src/observability/death_report.py",  # /proc/meminfo
}


def _iteration_faces(tree):
    faces = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.AsyncFor)) and isinstance(
            node.iter, ast.Name
        ) and node.iter.id in {"fh", "handle"}:
            faces.append(node.lineno)
    return faces


def test_no_unbounded_handle_iteration_outside_allowlist():
    offenders = {}
    for base in ("src", "scripts", "plugins"):
        root = ROOT / base
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.py")):
            rel = path.relative_to(ROOT).as_posix()
            if "dual_engine" in rel or rel in ALLOW:
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
            faces = _iteration_faces(tree)
            if faces:
                offenders[rel] = faces
    assert offenders == {}


def test_fixed_faces_read_segmented():
    for rel in FIXED:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "readline(" in text, rel
        assert _iteration_faces(ast.parse(text)) == [], rel


def test_anchor_giant_line_refused_and_normal_kept(tmp_path):
    from src.common.anchor_value import read_jsonl_records

    good = tmp_path / "a.jsonl"
    good.write_text('{"t": "x", "v": 1}\n\n{"t": "x", "v": 2}\n',
                    encoding="utf-8")
    assert [r["v"] for r in read_jsonl_records(str(good), "x")] == [1, 2]
    giant = tmp_path / "g.jsonl"
    giant.write_bytes(b'{"t": "x", "v": "' + b"A" * (2 * 1024 * 1024)
                      + b'"}\n')
    with pytest.raises(ValueError):
        read_jsonl_records(str(giant), "x")


def test_outbox_non_dict_and_giant_lines_skipped(tmp_path):
    from src.tasks.reminder_notify import _outbox_has_key

    path = tmp_path / "o.jsonl"
    path.write_text(
        '["KEY123"]\n'
        + "B" * (5 * 1024 * 1024) + "KEY123\n"
        + json.dumps({"idempotency_key": "KEY123"}) + "\n",
        encoding="utf-8",
    )
    assert _outbox_has_key(str(path), "KEY123") is True
    assert _outbox_has_key(str(path), "NOPE") is False
