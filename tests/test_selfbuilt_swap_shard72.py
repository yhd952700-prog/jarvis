"""shard72: team_service 队员产物落盘走 atomic_write 唯一权威。"""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/ai/team_service.py"
def test_artifact_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    assert "path.write_text(header" not in text
def test_artifact_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text(path, header" in text
