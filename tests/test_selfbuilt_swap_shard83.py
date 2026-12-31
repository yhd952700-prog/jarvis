"""shard83: memory export output via atomic_write."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/cli/memory_commands.py"
def test_memory_export_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(output, "w", encoding="utf-8")' not in text
    assert "json.dump(result, f" not in text
def test_memory_export_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "from src.common.atomic_write import atomic_write_text" in text
    assert "atomic_write_text(" in text
    assert "json.dumps(result, indent=2, ensure_ascii=False)" in text
