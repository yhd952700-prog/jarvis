"""shard67: backup sidecar 落盘走 atomic_write 唯一权威,不留直写弱副本。"""
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src/backup/backup_manager.py"


def test_no_handwritten_weak_write():
    text = SRC.read_text(encoding="utf-8")
    assert ".write_text(" not in text


def test_uses_atomic_write_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_json" in text
    assert "atomic_write_text" in text
