"""shard22 guard: orphan todo_value judgement deleted, not revived.

The deepagents-audit todo-list judgement had zero production callers
(git grep HEAD src/scripts/sidecar/packaging/installer/tests: only
its dated test outside the module itself). Task planning lives in
the real task system, not in an uncalled Python mirror.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_todo_value_deleted():
    assert not (ROOT / "src/common/todo_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "todo_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
