import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/ai/tools/browser_tools.py"


def test_browser_session_save_uses_atomic_write_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes" in text
    assert "os.replace" not in text
    assert "mkstemp" not in text


def test_browser_session_save_roundtrip_0600_and_symlink_safe(tmp_path):
    from src.ai.tools.browser_tools import BrowserSession

    victim = tmp_path / "victim.txt"
    victim.write_text("orig")
    target = tmp_path / "deep" / "sess.state"
    target.parent.mkdir()
    os.symlink(victim, str(target) + ".tmp")
    target.write_bytes(b"old")
    os.chmod(target, 0o644)
    s = BrowserSession(storage_state_path=target)

    class Ctx:
        def storage_state(self):
            return {"cookies": [], "origins": []}

    s._context = Ctx()
    for _ in range(50):
        out = s.save_storage_state()
        assert out == {"saved": True, "cookies": 0, "origins": 0}
        assert victim.read_text() == "orig"
        assert target.read_bytes() != b"old"
        if os.name == "posix":
            assert stat.S_IMODE(target.stat().st_mode) == 0o600
