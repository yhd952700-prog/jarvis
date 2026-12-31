"""Non-blocking jobs are a registered baseline set, not a habit.

cargo-check was added so a Dependabot major bump breaking the Rust SDK
build would not land unseen -- then given continue-on-error like the
findings-baseline jobs around it, so a broken build still reported a
green job and landed exactly as unseen as before. A compile check is
not a findings baseline: it either compiles or it does not, and the
last completed run (52335725373) shows the cargo check step itself
succeeding, so it gates for real now.

The remaining continue-on-error jobs are findings baselines (audit /
scan reports awaiting triage). Pin the exact set so a new job cannot
quietly join the non-blocking club, and a baseline job cannot quietly
leave it (flipping one to blocking is a deliberate batch, like this).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"

EXPECTED_NON_BLOCKING = {
    "codeql.yml": {"analyze"},
    "scancode.yml": {"scancode"},
    "scorecard.yml": {"scorecard"},
    "skillspector.yml": {"skillspector-sweep"},
    "supply-chain-audit.yml": {"govulncheck", "cargo-audit"},
    "whitehat-trigger73.yml": {"devskim", "applicationinspector", "spotbugs"},
}


def _non_blocking_jobs(text):
    jobs = set()
    current = None
    for line in text.splitlines():
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if m:
            current = m.group(1)
        elif current and re.match(r"^    continue-on-error:\s*true\s*$", line):
            jobs.add(current)
    return jobs


def test_cargo_check_gates_for_real():
    text = (WORKFLOWS / "supply-chain-audit.yml").read_text()
    assert "cargo-check" not in _non_blocking_jobs(text), (
        "cargo-check is continue-on-error: a Rust SDK build break "
        "reports green and lands unseen, the exact failure it was "
        "added to catch"
    )


def test_non_blocking_jobs_are_exactly_the_registered_baselines():
    actual = {}
    for path in sorted(WORKFLOWS.glob("*.yml")):
        jobs = _non_blocking_jobs(path.read_text())
        if jobs:
            actual[path.name] = jobs
    assert actual == EXPECTED_NON_BLOCKING, (
        f"non-blocking job set drifted: {actual} != "
        f"{EXPECTED_NON_BLOCKING}; joining/leaving the baseline set "
        "is a deliberate batch, not a drive-by"
    )
