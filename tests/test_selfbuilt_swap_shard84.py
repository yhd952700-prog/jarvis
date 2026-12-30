"""shard84: startup profile JSON output via atomic_write."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/gateway/startup_profile.py"
def test_startup_profile_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(out, "w", encoding="utf-8")' not in text
    assert "json.dump(payload, handle" not in text
def test_startup_profile_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "from src.common.atomic_write import atomic_write_text" in text
    assert "atomic_write_text(" in text
    assert "json.dumps(payload, ensure_ascii=False, indent=2)" in text
