"""One-off probe scripts and the stale bench baseline stay deleted.

scripts/_probe_*.py (8 files) were one-off investigation probes with zero
CI/Makefile/test/packaging consumers -- only each other and dated docs --
registered as dead in scripts/GATE-CLEANUP-REGISTER-20261217.md section 4.
scripts/bench_baseline_STALE.json likewise had no consumer; the live
baseline is scripts/bench_baseline.json. Pin both deletions so dead
probes cannot regrow under scripts/.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def test_no_one_off_probe_scripts_under_scripts():
    present = sorted(p.name for p in SCRIPTS.glob("_probe_*.py"))
    assert present == [], f"one-off probe scripts regrew under scripts/: {present}"


def test_stale_bench_baseline_stays_deleted_live_one_present():
    assert not (SCRIPTS / "bench_baseline_STALE.json").exists()
    assert (SCRIPTS / "bench_baseline.json").is_file()
