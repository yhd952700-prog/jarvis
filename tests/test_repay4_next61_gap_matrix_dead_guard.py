"""repay4-next61: GAP-MIGRATION-MATRIX dead-module references must be tombstoned.

Deleted src/ai modules (runtime_loop/agent_factory/lcore/organization/
collaboration/enoch/tools/vhl_benchmark) must not be presented as implemented;
every mention must sit on a tombstone line. Live authorities stay named.
"""
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs/spec/GAP-MIGRATION-MATRIX.md"
DEAD = [
    "runtime_loop.py", "agent_factory.py", "lcore.py", "organization.py",
    "collaboration.py", "enoch.py", "tools.py", "vhl_benchmark.py",
]
LIVE = ["agent_runtime.py", "goal_task_graph.py", "tool_registry.py",
        "perception.py", "world_interface.py", "economy.py"]


def _lines():
    return DOC.read_text(encoding="utf-8").splitlines()


def test_dead_modules_only_on_tombstone_lines():
    bad = [ln for ln in _lines()
           if any(d in ln for d in DEAD)
           and "墓碑" not in ln and "DELETED" not in ln]
    assert bad == [], bad


def test_no_false_all_closed_claims():
    text = DOC.read_text(encoding="utf-8")
    assert "全部闭环" not in text
    assert "已实现 21 / 21" not in text
    assert "21 个 Phase 全部已实现" not in text


def test_live_authorities_named():
    text = DOC.read_text(encoding="utf-8")
    for name in LIVE:
        assert name in text, name
