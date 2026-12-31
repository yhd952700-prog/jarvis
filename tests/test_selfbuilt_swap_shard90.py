"""shard90: trash record save via atomic_write_text."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/gateway/files.py"
def test_trash_record_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(_trash_record_path(backup_id), "w", encoding="utf-8")' not in text
    assert "json.dump(record, handle" not in text
def test_trash_record_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "    atomic_write_bytes,\n    atomic_write_text," in text
    assert "atomic_write_text(\n            _trash_record_path(backup_id)," in text
    assert "json.dumps(record, ensure_ascii=False)" in text
