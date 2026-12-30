"""repay4-next55: capability traceability dead audit/sre refs need tombstone.

docs/product/capability-traceability.md K09 still presented src/audit/ as a
legacy compatibility layer usable via import, K11 src/sre/disaster/ as basic
backup, K12 src/sre/scaling/ as config, ENOCH src/audit/ as legacy layer.
src/audit and src/sre are truly deleted (verified absent on integration);
live authorities are src/kernels/audit/, src/backup/, scripts/ops/backup.py.
Delete-face配套 blind spot: code deleted, traceability matrix still maps
capabilities onto air as live modules.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "product" / "capability-traceability.md"
DEAD = (
    "src/audit/",
    "src/sre/disaster/",
    "src/sre/scaling/",
    "libs/jarvis-core/metrics.py",
    "src/ai/langgraph_workflow.py",
    "src/knowledge/rag_pipeline.py",
)
LIVE = (
    "src/kernels/audit",
    "src/backup",
    "scripts/ops/backup.py",
    "src/security/audit_logger.py",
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
        and ("遗留兼容层" in line or "基础备份" in line)
        and "tombstone" not in line
    ]
    assert bad == [], bad


def test_dead_absent_live_present():
    for d in DEAD:
        assert not (ROOT / d).exists(), d
    for live in LIVE:
        assert (ROOT / live).exists(), live
