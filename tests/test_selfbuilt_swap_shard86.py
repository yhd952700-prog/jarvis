"""shard86: knowledge memory persist via atomic_write_json."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/knowledge/memory.py"
def test_memory_persist_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "open(persist_file, 'w', encoding='utf-8')" not in text
    assert "json.dump(data, f, indent=2, ensure_ascii=False)" not in text
def test_memory_persist_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "from ..common.atomic_write import atomic_write_json" in text
    assert "atomic_write_json(persist_file, data)" in text
