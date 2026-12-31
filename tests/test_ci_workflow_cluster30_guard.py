"""P0 Gate Check aggregates every ci.yml job, not a subset.

gate-check is the Go/No-go aggregate ("Only deploy when P0 gates
pass"), but its needs listed only 5 of the 15 other jobs. The other
10 -- merge-gate, windows-repro, guardrails, guardrails-extended,
lint, integration, smoke, build, architecture-gate,
console-readability -- are all unconditional blocking jobs, yet none
of them could turn the aggregate red: P0 Gate Check reported success
while e.g. lint or guardrails was failing, so anyone reading the
aggregate (or branch protection requiring it) saw green over red
jobs. Pin needs == every other job in the workflow and one watchdog
per needed job, so a job added later cannot silently stay outside
the aggregate.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CI = ROOT / ".github" / "workflows" / "ci.yml"


def _jobs_and_gate_block(text):
    jobs_section = text.split("\njobs:\n", 1)[1]
    jobs = re.findall(r"^  ([A-Za-z0-9_-]+):\s*$", jobs_section, re.M)
    gate = re.split(
        r"^  gate-check:\s*$", jobs_section, flags=re.M
    )[1]
    gate = re.split(r"^  [A-Za-z0-9_-]+:\s*$", gate, flags=re.M)[0]
    return jobs, gate


def test_gate_check_needs_every_other_job():
    jobs, gate = _jobs_and_gate_block(CI.read_text())
    m = re.search(r"^    needs: \[([^\]]*)\]\s*$", gate, re.M)
    assert m, "gate-check needs must stay a one-line list"
    needs = {n.strip() for n in m.group(1).split(",") if n.strip()}
    expected = set(jobs) - {"gate-check"}
    assert needs == expected, (
        f"gate-check needs {sorted(needs)} != every other ci.yml job "
        f"{sorted(expected)}; a blocking job outside the aggregate "
        "can fail while P0 Gate Check reports green"
    )


def test_gate_check_watchdogs_cover_every_needed_job():
    jobs, gate = _jobs_and_gate_block(CI.read_text())
    watched = set(re.findall(r"needs\.([A-Za-z0-9_-]+)\.result", gate))
    expected = set(jobs) - {"gate-check"}
    assert watched == expected, (
        f"gate-check watchdogs cover {sorted(watched)} != "
        f"{sorted(expected)}; every needed job needs a watchdog or "
        "its failure can silently skip the aggregate"
    )
