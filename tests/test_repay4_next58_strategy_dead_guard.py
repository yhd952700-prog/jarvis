"""repay4-next58: strategy doc must not present deleted faces as live."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "strategy-30-directions.md"
DEAD = [
    "src/ai/agent_factory.py", "src/ai/collaboration.py", "src/ai/committee.py",
    "src/ai/domain_templates.py", "src/ai/lcore.py",
    "src/ai/memory/semantic_network.py", "src/feedback/feedback_service.py",
    "src/sre/disaster/backup.py", "src/workflow/workflow.py",
    "src/ai/planner/", "src/automation/backends/", "src/compliance/",
    "src/datasets/", "src/feedback/", "src/mlops/", "src/pipelines/",
    "src/sre/disaster/", "src/storage/",
]
LIVE = ["src/ai/agent_runtime.py", "src/kernels/memory/", "src/backup/",
        "src/workflow/engine.py", "src/ai/economy.py"]


def test_dead_faces_absent_and_tombstoned():
    text = DOC.read_text(encoding="utf-8")
    for dead in DEAD:
        assert not (ROOT / dead).exists(), dead
        for line in text.splitlines():
            if dead in line:
                assert "已真删" in line or "tombstone" in line, (dead, line[:120])


def test_live_authorities_present():
    for live in LIVE:
        assert (ROOT / live).exists(), live


def test_no_fake_live_equivalent_claim():
    text = DOC.read_text(encoding="utf-8")
    assert text.count("已真删") >= 10
