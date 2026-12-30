"""shard79: encrypt_file/decrypt_file 落盘走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/security/encryption.py"
def test_file_crypto_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'Path(output_path).write_text(encrypted, encoding="utf-8")' not in text
    assert "Path(output_path).write_bytes(decrypted)" not in text
def test_file_crypto_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(output_path, encrypted)" in text
    assert "atomic_write_bytes(output_path, decrypted)" in text
