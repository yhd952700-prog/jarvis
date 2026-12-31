"""shard88: transparency anchor log save via atomic_write_text."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/kernels/audit/transparency_anchor.py"
def test_anchor_log_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(path, "w", encoding="utf-8")' not in text
    assert "fh.write(json.dumps" not in text
def test_anchor_log_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "from src.common.atomic_write import atomic_write_text" in text
    assert "atomic_write_text(path," in text
    assert '"t": "anchor"' in text
