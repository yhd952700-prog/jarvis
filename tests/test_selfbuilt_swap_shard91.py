"""shard91: account_settings sync save via atomic_write_text."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/sync/adapters.py"
def test_account_settings_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert 'open(path, "w", encoding="utf-8")' not in text
    assert "json.dump(payload, fh" not in text
def test_account_settings_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "from ..common.atomic_write import atomic_write_text" in text
    assert "atomic_write_text(\n                path, json.dumps(payload, ensure_ascii=False, indent=1))" in text
