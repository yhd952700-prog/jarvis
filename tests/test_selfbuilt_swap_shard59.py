import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/common/integrity_key.py"


def test_registry_rewrite_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "def _atomic_write(" not in text
    assert "atomic_write_text(path, text)" in text
    assert "_tighten_permissions(path)" in text


def test_atomic_authority_roundtrip_symlink_safe(tmp_path):
    from src.common.atomic_write import atomic_write_text

    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL", encoding="utf-8")
    target = tmp_path / "human_identities.json"
    target.symlink_to(victim)
    payload = {"humans": [{"id": "a"}]}
    atomic_write_text(target, json.dumps(payload) + "\n")
    assert victim.read_text(encoding="utf-8") == "ORIGINAL"
    assert not target.is_symlink()
    assert json.loads(target.read_text(encoding="utf-8")) == payload
    assert target.stat().st_mode & 0o777 == 0o600
    assert not list(tmp_path.glob("*.tmp"))
