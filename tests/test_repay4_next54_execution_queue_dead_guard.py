"""repay4-next54: living execution queue dead sre refs must carry tombstone.

docs/autonomous/EXECUTION-QUEUE.md (self-described LIVING) still presented
src/sre/disaster/backup.py as fixed and neither-retired (Q5.1/U33) and
tests/sre/ as existing DR coverage (Q5.3). src/sre and tests/sre are truly
deleted (verified absent on integration); live backup authorities are
src/backup/ and scripts/ops/backup.py. Delete-face配套 blind spot: code
deleted, living queue still scheduling air as resolved live work.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "autonomous" / "EXECUTION-QUEUE.md"
DEAD = (
    "src/sre/disaster/backup.py",
    "tests/sre/test_disaster_backup.py",
    "tests/sre/test_ops_backup.py",
    "tests/sre/",
)
LIVE = (
    "scripts/ops/backup.py",
    "src/backup/backup_manager.py",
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
        and ("neither retired" in line or "now exists" in line)
        and "tombstone" not in line
    ]
    assert bad == [], bad


def test_dead_absent_live_present():
    for d in DEAD:
        assert not (ROOT / d).exists(), d
    for live in LIVE:
        assert (ROOT / live).exists(), live
