"""shard74: voice_speak wav 落盘走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/ai/tools/voice_tools.py"
def test_wav_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "target.write_bytes(bytes(wav_bytes))" not in text
def test_wav_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(target, bytes(wav_bytes))" in text
