"""shard105: auth secrets migration copy via atomic_write sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/gateway/auth.py"
def test_secrets_migration_not_direct_copy():
    text = SRC.read_text(encoding="utf-8")
    assert "shutil.copy2(DEFAULT_SECRETS_PATH, new_path)" not in text
def test_secrets_migration_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "read_bounded_bytes(\n                        DEFAULT_SECRETS_PATH, 16 * 1024 * 1024)" in text
    assert "    atomic_write_bytes,\n    atomic_write_text," in text
