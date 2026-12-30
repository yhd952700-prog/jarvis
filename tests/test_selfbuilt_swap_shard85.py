"""shard85: sandbox store _save via atomic_write."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/plugins/sandbox/store.py"
def test_sandbox_store_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "open(self.storage_path, 'w', encoding='utf-8')" not in text
    assert "json.dump(data, f, indent=2)" not in text
def test_sandbox_store_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "from src.common.atomic_write import atomic_write_text" in text
    assert "atomic_write_text(self.storage_path, json.dumps(data, indent=2))" in text
