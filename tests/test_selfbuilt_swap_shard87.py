"""shard87: plugin registry index save via atomic_write_text."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/kernels/plugin/__init__.py"
def test_registry_index_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(index_path, "w", encoding="utf-8")' not in text
    assert "json.dump(data, f, indent=2" not in text
def test_registry_index_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text" in text
    assert "atomic_write_text(index_path, json.dumps(" in text
    assert "default=_json_default" in text
