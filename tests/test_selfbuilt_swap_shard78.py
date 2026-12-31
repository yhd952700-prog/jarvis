"""shard78: master key save 走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/security/encryption.py"
def test_key_save_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "Path(path).write_bytes(base64.urlsafe_b64encode(key))" not in text
def test_key_save_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(path, base64.urlsafe_b64encode(key))" in text
