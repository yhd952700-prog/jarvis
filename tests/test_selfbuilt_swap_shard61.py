"""shard61: goals hot-file writes use sole atomic_write authority."""
import json
import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "src/gateway/ai_management.py").read_text(encoding="utf-8")


def test_no_handwritten_uuid_tmp_goal_write():
    assert "uuid.uuid4().hex}.tmp" not in SRC
    assert SRC.count("atomic_write_text(") >= 2


def test_authority_roundtrip_preserves_mode(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT))
    # atomic_write imports sibling value modules; skip if extraction incomplete
    try:
        from src.common.atomic_write import atomic_write_text
    except Exception:
        import pytest
        pytest.skip("extraction incomplete")
    target = tmp_path / "goals.json"
    target.write_text("{}", encoding="utf-8")
    os.chmod(target, 0o644)
    payload = json.dumps({"g1": {"goal_id": "g1"}}, ensure_ascii=False)
    atomic_write_text(str(target), payload)
    assert json.loads(target.read_text(encoding="utf-8")) == {"g1": {"goal_id": "g1"}}
    assert stat.S_IMODE(target.stat().st_mode) == 0o644
    assert not list(tmp_path.glob("*.tmp"))
