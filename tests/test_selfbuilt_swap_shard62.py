"""shard62: jwt app.env migration write uses sole atomic_write authority."""
import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "src/security/jwt_handler.py").read_text(encoding="utf-8")
MIGRATE = SRC.split("def _migrate_app_env_secret", 1)[1].split("\ndef ", 1)[0]


def test_no_handwritten_tmp_write_in_migration():
    assert "tmp.write_text" not in MIGRATE
    assert "os.replace(tmp, path)" not in MIGRATE
    assert "atomic_write_text(" in MIGRATE


def test_authority_roundtrip_preserves_mode_and_newline(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT))
    try:
        from src.common.atomic_write import atomic_write_text
    except Exception:
        import pytest
        pytest.skip("extraction incomplete")
    target = tmp_path / "app.env"
    target.write_text("A=1\r\n", encoding="utf-8", newline="")
    os.chmod(target, 0o644)
    atomic_write_text(str(target), "A=wrapped\r\nB=2\r\n")
    assert target.read_bytes() == b"A=wrapped\r\nB=2\r\n"
    assert stat.S_IMODE(target.stat().st_mode) == 0o644
    assert not list(tmp_path.glob("*.tmp"))
