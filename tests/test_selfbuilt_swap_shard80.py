"""shard80: backup CLI sealed archive/recovery key 走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/cli/backup_commands.py"
def test_backup_cli_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "sealed_path.write_bytes(sealed_bytes)" not in text
    assert 'Path(args.output).write_text(text, encoding="utf-8")' not in text
def test_backup_cli_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(sealed_path, sealed_bytes)" in text
    assert "atomic_write_text(args.output, text)" in text
