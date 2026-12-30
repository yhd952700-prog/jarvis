"""shard45: desktop auto-login hand-rolled atomic write deleted.

src/desktop/auto_login.py carried its own _atomic_write (random-name
O_EXCL temp + os.replace, no fsync, no replace retry) while the sole
authority src.common.atomic_write.atomic_write_bytes already does
mkstemp O_EXCL + 0600 for new files + fsync + directory fsync +
Windows sharing-violation replace retry, and never follows a planted
symlink (replace swaps the link itself). The desktop copy was a
second, weaker authority for the same job; consent and credential
writes now go through the sole authority. Do not re-add a local
atomic-write copy in auto_login.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTO_LOGIN = ROOT / "src/desktop/auto_login.py"


def test_auto_login_has_no_handrolled_atomic_write():
    text = AUTO_LOGIN.read_text(encoding="utf-8")
    assert "def _atomic_write" not in text


def test_auto_login_uses_sole_atomic_authority():
    text = AUTO_LOGIN.read_text(encoding="utf-8")
    assert "from src.common.atomic_write import atomic_write_bytes" in text
    assert text.count("atomic_write_bytes(") >= 2
