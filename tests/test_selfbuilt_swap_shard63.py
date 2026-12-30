"""shard63: app_env_secrets 迁移落盘走 atomic_write 唯一权威,不留手写弱副本。"""
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src/security/app_env_secrets.py"


def test_no_handwritten_atomic_copy():
    text = SRC.read_text(encoding="utf-8")
    assert "os.replace(" not in text
    assert ".write_text(" not in text


def test_uses_atomic_write_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text" in text
