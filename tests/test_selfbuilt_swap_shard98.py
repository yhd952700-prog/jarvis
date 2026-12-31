"""shard98: reminder balloon script via atomic_write_text sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/tasks/reminder_notify.py"
def test_script_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(path, "w", encoding="utf-8")' not in text
def test_script_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(path, _PS_SCRIPT)" in text
