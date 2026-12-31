"""shard93: external plugin input.json via atomic_write_text sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/gateway/external_plugin_sandbox.py"
def test_input_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(input_path, "w", encoding="utf-8")' not in text
def test_input_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(input_path" in text
