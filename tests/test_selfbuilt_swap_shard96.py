"""shard96: audit quarantine marker via atomic_write_json sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/kernels/audit/__init__.py"
def test_marker_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(marker_path, "w", encoding="utf-8")' not in text
def test_marker_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_json(marker_path, marker)" in text
