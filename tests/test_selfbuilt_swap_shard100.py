"""shard100: skill single-file staging via atomic_write_bytes sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/gateway/skill_install.py"
def test_single_file_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(main_path, "wb")' not in text
def test_single_file_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(main_path, data)" in text
