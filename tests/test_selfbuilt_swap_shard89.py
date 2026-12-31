"""shard89: external anchor save via atomic_write_text."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/kernels/audit/external_anchor.py"
def test_external_anchor_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(path, "w", encoding="utf-8")' not in text
    assert "fh.write(" not in text
def test_external_anchor_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "from src.common.atomic_write import atomic_write_text" in text
    assert "atomic_write_text(" in text
    assert '"t": "extanchor"' in text
