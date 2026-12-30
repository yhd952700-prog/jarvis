import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/common/packaging_value.py"


def test_packaging_atomic_replace_uses_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text" in text
    assert "os.replace" not in text
    assert "mkstemp" not in text
    assert "import tempfile" not in text


def test_atomic_replace_roundtrip_symlink_safe(tmp_path):
    from src.common.packaging_value import atomic_replace_text

    victim = tmp_path / "victim.txt"
    victim.write_text("orig", encoding="utf-8")
    target = tmp_path / "deep" / "manifest.json"
    target.parent.mkdir()
    os.symlink(victim, target)
    for i in range(50):
        atomic_replace_text(target, f'{{"n": {i}}}\n')
        assert victim.read_text(encoding="utf-8") == "orig"
        assert target.read_text(encoding="utf-8") == f'{{"n": {i}}}\n'
        assert not target.is_symlink()
    if os.name == "posix":
        os.chmod(target, 0o644)
        atomic_replace_text(target, "{}\n")
        assert stat.S_IMODE(target.stat().st_mode) == 0o644
