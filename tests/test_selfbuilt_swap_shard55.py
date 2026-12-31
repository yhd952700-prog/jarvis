import base64
import hashlib
import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/backup/backup_manager.py"


def _entry(raw: bytes) -> dict:
    return {
        "content_b64": base64.b64encode(raw).decode("ascii"),
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def test_backup_restore_uses_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes" in text
    assert ".restore-tmp" not in text
    assert "os.replace" not in text


def test_write_restored_file_symlink_safe_roundtrip(tmp_path):
    from src.backup.backup_manager import BackupManager

    victim = tmp_path / "victim.bin"
    victim.write_bytes(b"orig")
    target = tmp_path / "deep" / "restored.db"
    target.parent.mkdir()
    # Predictable fixed temp name of the old hand-rolled copy: a planted
    # symlink there must never be followed.
    os.symlink(victim, target.with_name(target.name + ".restore-tmp"))
    for i in range(50):
        raw = f"restore-{i}".encode()
        assert BackupManager._write_restored_file(
            target, _entry(raw), is_sqlite=True
        ) == len(raw)
        assert victim.read_bytes() == b"orig"
        assert target.read_bytes() == raw
    if os.name == "posix":
        os.chmod(target, 0o644)
        BackupManager._write_restored_file(target, _entry(b"{}"), is_sqlite=False)
        assert stat.S_IMODE(target.stat().st_mode) == 0o644
