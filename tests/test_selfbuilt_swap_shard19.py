"""shard19 guard: orphan learning_value judgement deleted, not revived.

The Agno-audit learning-transfer judgement had zero production
callers (git grep HEAD: only itself, its dated test, and docs
history).  Space isolation stays enforced by the real Space
boundary code, not by an uncalled Python mirror.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_learning_value_deleted():
    assert not (ROOT / "src/common/learning_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "learning_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
