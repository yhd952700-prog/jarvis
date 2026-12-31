"""shard77: FileTool write 走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/ai/tools/builtin.py"
def test_file_write_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "resolved.write_text(content" not in text
def test_file_write_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(resolved, content)" in text
