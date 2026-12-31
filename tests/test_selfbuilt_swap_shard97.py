"""shard97: identity torn-tail sidecar via atomic_write_text sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/kernels/identity/_persistence.py"
def test_sidecar_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(sidecar, "w", encoding="utf-8")' not in text
def test_sidecar_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(sidecar, text[torn_at:])" in text
