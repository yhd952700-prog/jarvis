"""shard76: pollinations 出图落盘走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/media/providers.py"
def test_image_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "out_path.write_bytes(data)" not in text
def test_image_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(out_path, data)" in text
