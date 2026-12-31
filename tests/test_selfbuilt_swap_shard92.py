"""shard92: goal sentinel write via atomic_write_text sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/gateway/ai_management.py"
def test_goal_sentinel_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(sentinel, "w", encoding="utf-8")' not in text
def test_goal_sentinel_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(sentinel, payload)" in text
