"""shard106: jwt revocation legacy DB adoption via atomic_write sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/security/jwt_handler.py"
def test_revocation_adoption_not_direct_copy():
    text = SRC.read_text(encoding="utf-8")
    assert "shutil.copy2(legacy, new_path)" not in text
    assert "    import shutil\n" not in text
def test_revocation_adoption_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(new_path, Path(legacy).read_bytes())" in text
    assert "from ..common.atomic_write import atomic_write_bytes, atomic_write_text, exclusive_file_lock" in text
