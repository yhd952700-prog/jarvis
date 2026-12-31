"""shard60: _purge_archived_goals 手写 tmp+replace 换唯一权威。"""
import ast
import gzip
import os
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _purge_segment() -> str:
    src = (ROOT / "src/gateway/ai_management.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_purge_archived_goals":
            return ast.get_source_segment(src, node) or ""
    raise AssertionError("_purge_archived_goals not found")


def test_purge_uses_atomic_authority_not_handrolled_tmp():
    seg = _purge_segment()
    assert "atomic_write_bytes" in seg
    assert "uuid.uuid4" not in seg
    assert "os.replace" not in seg


def test_authority_gzip_roundtrip_preserves_mode_and_symlink(tmp_path):
    from src.common.atomic_write import atomic_write_bytes

    kept = ['{"id":1}', '{"id":2}']
    payload = gzip.compress(("\n".join(kept) + "\n").encode("utf-8"))
    target = tmp_path / "shard.jsonl.gz"
    target.write_bytes(b"old")
    os.chmod(target, 0o644)
    atomic_write_bytes(target, payload)
    assert gzip.decompress(target.read_bytes()).decode() == '{"id":1}\n{"id":2}\n'
    assert stat.S_IMODE(os.stat(target).st_mode) == 0o644
    victim = tmp_path / "victim.txt"
    victim.write_text("keep", encoding="utf-8")
    link = tmp_path / "link.jsonl"
    link.symlink_to(victim)
    atomic_write_bytes(link, b"new\n")
    assert victim.read_text(encoding="utf-8") == "keep"
    assert not link.is_symlink() and link.read_bytes() == b"new\n"
