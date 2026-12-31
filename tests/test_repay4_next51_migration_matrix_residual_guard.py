"""repay4-next51: migration-matrix residual dead rows must carry tombstone.

next47 tombstoned identity/audit/mlops/storage/feedback/datasets rows, but
23 further src paths listed as KEEP/EXTEND/REFACTOR/REPLACE + PLANNED do
not exist in the tree at all (verified against git ls-tree). Scheduling
migration work for air is the same delete-face配套 blind spot.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "architecture" / "migration-matrix.md"
DEAD = (
    "src/adapters/observability/",
    "src/ai/agent_factory.py",
    "src/ai/command_processor.py",
    "src/ai/cost_tracker.py",
    "src/ai/orchestrator.py",
    "src/ai/planner.py",
    "src/ai/tools.py",
    "src/ai/workflow_bridge.py",
    "src/ai/workforce/employee.py",
    "src/business/",
    "src/crm/",
    "src/deployment/",
    "src/evolve/growth.py",
    "src/integrations/providers.py",
    "src/integrations/translation.py",
    "src/integrations/vault.py",
    "src/knowledge/company_brain.py",
    "src/knowledge/rag_pipeline.py",
    "src/security/policy.py",
    "src/security/sandbox/",
    "src/security/secrets.py",
    "src/workflow/executor.py",
    "src/workflow/trade_templates.py",
)


def _lines():
    return DOC.read_text(encoding="utf-8").splitlines()


def test_residual_dead_refs_carry_tombstone():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if any(d in line for d in DEAD) and "truly deleted" not in line
    ]
    assert bad == [], bad


def test_no_live_action_scheduled_for_residual_dead():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if any(d in line for d in DEAD)
        and "仅活部" not in line
        and any(
            a in line
            for a in ("**KEEP**", "**EXTEND**", "**REFACTOR**", "**REPLACE**", "PLANNED")
        )
    ]
    assert bad == [], bad


def test_residual_dead_absent_live_authorities_present():
    for dead in DEAD:
        assert not (ROOT / dead.rstrip("/")).exists(), dead
    assert (ROOT / "src" / "kernels" / "identity").exists()
    assert (ROOT / "src" / "kernels" / "audit").exists()
