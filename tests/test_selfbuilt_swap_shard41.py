"""shard41 guard: zero orphan *_value judgement modules (machine gate).

Full re-scan 2026-12-30: src/common holds 450 *_value modules and every
one has at least one production reference outside itself (src/scripts/
sidecar/packaging/installer). The zero-production-reference orphan pool
that shards 33-40 deleted one by one is now 0. This guard fails if a new
uncalled *_value judgement module lands: judgement without a production
caller is not a function, delete it or wire it.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r"\b([a-z][a-z0-9_]*_value)\b")


def _orphan_value_modules(root):
    common = root / "src" / "common"
    modules = {p.stem: p for p in common.glob("*_value.py")}
    referenced = set()
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        base_root = root / base
        if not base_root.exists():
            continue
        for path in base_root.rglob("*"):
            if not path.is_file() or path.suffix not in (".py", ".ts", ".js"):
                continue
            if "node_modules" in path.parts:
                continue
            if path.parent == common and path.stem in modules:
                continue
            try:
                text = path.read_text(errors="ignore")
            except OSError:
                continue
            referenced |= set(TOKEN.findall(text)) & modules.keys()
    return sorted(set(modules) - referenced)


def test_no_orphan_value_judgement_modules():
    assert _orphan_value_modules(ROOT) == []


def test_guard_detects_orphan(tmp_path):
    common = tmp_path / "src" / "common"
    common.mkdir(parents=True)
    (common / "used_value.py").write_text("X = 1\n")
    (common / "orphan_value.py").write_text("Y = 2\n")
    caller = tmp_path / "src" / "caller.py"
    caller.write_text("from src.common.used_value import X\n")
    assert _orphan_value_modules(tmp_path) == ["orphan_value"]
