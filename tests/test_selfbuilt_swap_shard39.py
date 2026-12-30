"""shard39 guard: orphan memory_update_value judgement deleted, not revived.

The Mem0 audit memory-write operation judgement had zero production
callers (git grep integration src/scripts/sidecar/packaging/
installer/tests: only its dated audit test). Real memory writes stay
with their live authorities, not an uncalled judgement module.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_memory_update_value_deleted():
    assert not (ROOT / "src/common/memory_update_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "memory_update_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
