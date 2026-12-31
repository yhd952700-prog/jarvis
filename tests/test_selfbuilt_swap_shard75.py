"""shard75: image_generate 显式 out_path 落盘走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/ai/tools/media_tools.py"
def test_image_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "target.write_bytes(result.path.read_bytes())" not in text
def test_image_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(target, read_bounded_bytes(result.path))" in text
