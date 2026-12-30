"""shard71: startup_migration migration.log 三处落盘走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/upgrade/startup_migration.py"
def test_migration_log_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "log_path.write_text(" not in text
def test_migration_log_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert text.count("atomic_write_text(log_path") == 3
