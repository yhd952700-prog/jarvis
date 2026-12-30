"""shard46: employee-budget store hand-rolled atomic write deleted.

src/ai/budget.py _Store._write carried its own mkstemp + fsync +
os.replace copy (no directory fsync, no Windows sharing-violation
replace retry, no orphan-temp cleanup) while the sole authority
src.common.atomic_write.atomic_write_text already does all of that
and never follows a planted symlink. Budget writes now go through
the sole authority; do not re-add a local atomic-write copy.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUDGET = ROOT / "src/ai/budget.py"


def test_budget_has_no_handrolled_atomic_write():
    text = BUDGET.read_text(encoding="utf-8")
    assert "tempfile" not in text
    assert "mkstemp" not in text
    assert "os.replace" not in text


def test_budget_uses_sole_atomic_authority():
    text = BUDGET.read_text(encoding="utf-8")
    assert "from src.common.atomic_write import atomic_write_text" in text
    assert "atomic_write_text(self.path, payload)" in text
