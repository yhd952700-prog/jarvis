import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/workbench/agent_identity.py"


def test_rollback_uses_atomic_write_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes" in text
    assert "os.replace" not in text
    assert "rollback-tmp" not in text


def test_rollback_roundtrip_symlink_safe(tmp_path):
    from src.workbench.agent_identity import rollback_file

    victim = tmp_path / "victim.txt"
    victim.write_text("orig")
    target = tmp_path / "deep" / "store.json"
    target.parent.mkdir()
    backup = tmp_path / "store.json.bak-identity-backfill-1"
    backup.write_bytes(b'{"restored": true}')
    # Predictable old tmp name pre-planted as symlink must not be followed.
    os.symlink(victim, str(target) + ".rollback-tmp")
    target.write_bytes(b"old")
    os.chmod(target, 0o644)
    for _ in range(50):
        rollback_file(str(target), str(backup))
        assert victim.read_text() == "orig"
        assert target.read_bytes() == b'{"restored": true}'
        assert backup.read_bytes() == b'{"restored": true}'
        if os.name == "posix":
            assert stat.S_IMODE(target.stat().st_mode) == 0o644
