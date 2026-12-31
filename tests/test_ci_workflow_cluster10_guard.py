"""Downstream gate jobs must run on upstream failure, not on cancel.

CRITICAL-5 pins job-level ``if: always()`` so a red upstream turns
downstream gates red instead of silently skipping them. Bare
``always()`` also fires when the whole run is cancelled -- and
cluster4 added cancel-in-progress concurrency, so every superseded
push now starts its downstream security/lint/gate jobs on a dead
run, burning runner minutes and delaying the terminal state.
``always() && !cancelled()`` keeps the CRITICAL-5 semantics (the
watchdog verifier only requires the literal ``always()``) while
letting a cancelled run actually stop. Step-level ``always()``
(evidence upload, teardown inside a running job) is untouched.
"""
import pathlib
import re

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"
JOB_IF = re.compile(r"^    if:.*always\(\)")


def _job_level_always():
    found = []
    for path in sorted(WF.glob("*.yml")):
        for i, line in enumerate(path.read_text().splitlines(), 1):
            if JOB_IF.match(line):
                found.append((path.name, i, line.strip()))
    return found


def test_gate_jobs_do_not_run_on_cancelled_run():
    found = _job_level_always()
    assert found, "no job-level always() gates found; scan is broken"
    bad = [f"{f}:{n}: {cond}" for f, n, cond in found if "!cancelled()" not in cond]
    assert bad == []
