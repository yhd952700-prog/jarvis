"""shard99: reminder balloon payload via atomic_write_text sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/tasks/reminder_notify.py"
def test_payload_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(payload_path, "w", encoding="utf-8")' not in text
def test_payload_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(payload_path, json.dumps(payload, ensure_ascii=False))" in text
