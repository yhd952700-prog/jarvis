"""shard82: selfupgrade pages_check evidence via atomic_write."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/selfupgrade/install.py"
def test_pages_check_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert '").write_text(output, encoding="utf-8")' not in text
def test_pages_check_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert 'atomic_write_text(Path(evidence_root) / "pages_check.txt", output)' in text
