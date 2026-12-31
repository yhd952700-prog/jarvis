"""repay4-next52: existing-codebase-audit dead refs must carry tombstone.

The audit snapshot still lists truly-deleted src paths as complete/current
key entries (identity/mlops/security policy/secrets/audit_policy etc.,
verified absent against git ls-tree). Delete-face配套 blind spot: code
deleted, audit doc still scheduling/claiming air as live.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "architecture" / "existing-codebase-audit.md"
DEAD = (
    "src/adapters/observability/",
    "src/ai/agents.py",
    "src/ai/command_processor.py",
    "src/ai/cost_tracker.py",
    "src/ai/orchestrator.py",
    "src/ai/planner.py",
    "src/ai/tools.py",
    "src/ai/workflow_bridge.py",
    "src/api/routes/crm.py",
    "src/business/",
    "src/crm/",
    "src/database/",
    "src/evolve/growth.py",
    "src/identity/",
    "src/integrations/providers.py",
    "src/integrations/translation.py",
    "src/knowledge/company_brain.py",
    "src/knowledge/rag_pipeline.py",
    "src/mlops/",
    "src/modules/ceo_dashboard_module.py",
    "src/security/audit_policy.py",
    "src/security/policy.py",
    "src/security/sandbox/",
    "src/security/secrets.py",
    "src/storage/",
    "src/workflow/executor.py",
    "src/workflow/trade_templates.py",
    "src/workforce/",
)


def _lines():
    return DOC.read_text(encoding="utf-8").splitlines()


def test_dead_refs_carry_tombstone():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if any(d in line for d in DEAD) and "truly deleted" not in line
    ]
    assert bad == [], bad


def test_no_live_claim_for_dead():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if any(d in line for d in DEAD)
        and "truly deleted" in line
        and any(a in line for a in ("✅ `src/identity/` 完整", "关键代码入口"))
        and "tombstone" not in line
    ]
    assert bad == [], bad


def test_dead_absent_live_authorities_present():
    for dead in DEAD:
        assert not (ROOT / dead.rstrip("/")).exists(), dead
    assert (ROOT / "src" / "kernels" / "identity").exists()
    assert (ROOT / "src" / "kernels" / "audit").exists()
    assert (ROOT / "src" / "permission_center").exists()
