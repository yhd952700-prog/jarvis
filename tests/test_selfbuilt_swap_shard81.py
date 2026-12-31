"""shard81: upgrade CLI compat snapshot 走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/upgrade/cli.py"
def test_upgrade_cli_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'out_path.write_text(snapshot, encoding="utf-8")' not in text
def test_upgrade_cli_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(out_path, snapshot)" in text
