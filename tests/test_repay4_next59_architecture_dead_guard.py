"""repay4-next59: ARCHITECTURE must not present deleted faces as live."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "ARCHITECTURE.md"
DEAD = ["src/ai/runtime_loop.py", "src/ai/agent_factory.py"]
LIVE = ["src/ai/agent_runtime.py"]


def test_dead_faces_absent_and_tombstoned():
    text = DOC.read_text(encoding="utf-8")
    for dead in DEAD:
        assert not (ROOT / dead).exists(), dead
        for line in text.splitlines():
            if dead in line or Path(dead).name in line:
                assert "已真删" in line or "tombstone" in line, (dead, line[:120])


def test_live_authorities_present():
    for live in LIVE:
        assert (ROOT / live).exists(), live


def test_no_fake_complete_claim():
    text = DOC.read_text(encoding="utf-8")
    assert "runtime_loop.py` + `agent_factory.py`" not in text
    assert text.count("已真删") >= 2
