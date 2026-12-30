"""shard73: wake 关键词文件落盘走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/voice/wake.py"
def test_keywords_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "path.write_text(KWS_KEYWORDS" not in text
def test_keywords_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(path, KWS_KEYWORDS" in text
