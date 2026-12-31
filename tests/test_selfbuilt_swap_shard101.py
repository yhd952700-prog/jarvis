"""shard101: whisper.cpp temp audio via atomic_write_bytes sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/voice/stt.py"
def test_temp_audio_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "audio_path.write_bytes(data)" not in text
def test_temp_audio_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(audio_path, data)" in text
