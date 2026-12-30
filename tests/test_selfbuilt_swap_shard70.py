"""shard70: startup_migration manifest-before 落盘走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/upgrade/startup_migration.py"
def test_manifest_before_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'manifest-before.json").write_text(' not in text
def test_manifest_before_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(" in text and "manifest-before.json" in text
