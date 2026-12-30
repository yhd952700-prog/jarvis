import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/gateway/files.py"


def test_gateway_files_save_upload_use_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes" in text
    assert "os.replace" not in text
    assert ".save-" not in text
    assert ".upload-" not in text


def test_atomic_write_roundtrip_symlink_safe(tmp_path):
    from src.common.atomic_write import atomic_write_bytes

    victim = tmp_path / "victim.bin"
    victim.write_bytes(b"orig")
    target = tmp_path / "deep" / "upload.bin"
    target.parent.mkdir()
    os.symlink(victim, target)
    for i in range(50):
        atomic_write_bytes(target, f"n={i}".encode())
        assert victim.read_bytes() == b"orig"
        assert target.read_bytes() == f"n={i}".encode()
        assert not target.is_symlink()
    if os.name == "posix":
        os.chmod(target, 0o644)
        atomic_write_bytes(target, b"{}")
        assert stat.S_IMODE(target.stat().st_mode) == 0o644
