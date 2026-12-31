"""repay4-next60: CAPABILITY-REGISTRY 十源表死模块不得标 IMPLEMENTED。

agent_factory/runtime_loop/lcore/organization/collaboration/enoch/
domain_templates 已删（integration 实测不存在），活权威
src/ai/agent_runtime.py 在场；死引用只能出现在墓碑行。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "spec" / "CAPABILITY-REGISTRY.md"
DEAD = [
    "agent_factory.py",
    "runtime_loop.py",
    "lcore.py",
    "organization.py",
    "collaboration.py",
    "enoch.py",
    "domain_templates.py",
]
LIVE_ROWS = ["perception.py", "ada.py", "world_interface.py",
             "governance.py", "personal_context.py"]


def _lines():
    return DOC.read_text(encoding="utf-8").splitlines()


def test_dead_modules_not_claimed_implemented():
    bad = [ln for ln in _lines()
           if any(d in ln for d in DEAD)
           and "IMPLEMENTED" in ln and "墓碑" not in ln]
    assert bad == [], bad


def test_dead_refs_only_on_tombstone_lines():
    bad = [ln for ln in _lines()
           if any(d in ln for d in DEAD) and "墓碑" not in ln]
    assert bad == [], bad


def test_live_rows_and_authority_kept():
    text = DOC.read_text(encoding="utf-8")
    for name in LIVE_ROWS:
        assert name in text, name
    assert "src/ai/agent_runtime.py" in text
