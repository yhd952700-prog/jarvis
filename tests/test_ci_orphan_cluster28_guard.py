"""Orphan cluster28 guard: one-off dead scripts stay deleted.

Deleted 2026-12-30 (zero references outside themselves in the whole
repo, verified by basename scan excluding skills/click-audit):
- scripts/e6a_check.py: wave evidence script, hardcoded
  /home/hatch venv + evidence paths, cannot run anywhere else.
- scripts/repro_metrics_cardinality.py: 2026-11-07 defect repro;
  cardinality behaviour is covered by tests/observability/
  test_metrics_phase4.py and the scrape guard.
- scripts/repro_audit_realapp.py + scripts/repro_audit_reclaim.py:
  2026-12-03 audit-store measurement pair, only referenced each other.
- scripts/button_opt_verify.py: file:// prototype click probe,
  superseded by live-backend verification scripts.

Remaining top-level scripts with hardcoded /home/hatch paths are the
documented wave checks e6b/e12 (FRONTEND-CANON.md); pin that set so a
new hardcoded-home script cannot land silently.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED = (
    "e6a_check.py",
    "repro_metrics_cardinality.py",
    "repro_audit_realapp.py",
    "repro_audit_reclaim.py",
    "button_opt_verify.py",
)
HARDCODED_HOME_ALLOWED = {"e6b_check.py", "e12_bilingual_check.py"}


def test_deleted_one_off_scripts_stay_deleted():
    for name in DELETED:
        assert not (ROOT / "scripts" / name).exists(), name
    for sub in ("scripts", "packaging", "tests", ".github"):
        base = ROOT / sub
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if path.suffix not in {".py", ".sh", ".ps1", ".yml", ".yaml", ".toml", ".md"}:
                continue
            if path.name == Path(__file__).name:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for name in DELETED:
                assert name not in text, f"{name} referenced by {path}"


def test_no_new_hardcoded_home_scripts():
    scripts = ROOT / "scripts"
    offenders = {
        p.name
        for p in scripts.glob("*.py")
        if "/home/hatch" in p.read_text(encoding="utf-8", errors="ignore")
    }
    assert offenders <= HARDCODED_HOME_ALLOWED, offenders
    assert HARDCODED_HOME_ALLOWED <= {p.name for p in scripts.glob("*.py")}
