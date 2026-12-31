"""Every workflow job declares timeout-minutes (ci-workflow-cluster3).

Jobs without a timeout inherit GitHub's 360-minute ceiling: a hung
security/observability/gate job burns a runner for six hours and the
CRITICAL-5 watchdog cascade stays red with no terminal state. Sibling
jobs in ci.yml already pin 10-60; the 13 jobs that never got one are
pinned now and this guard keeps the hole closed.
"""
import pathlib
import re

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"


def test_every_job_has_timeout():
    bad = []
    for p in sorted(WF.glob("*.yml")):
        injobs = False
        job = None
        hast = False

        def flush():
            if job and not hast:
                bad.append(f"{p.name}:{job}")

        for ln in p.read_text().splitlines():
            if re.match(r"^jobs:\s*$", ln):
                injobs = True
                continue
            if injobs:
                m = re.match(r"^  ([\w-]+):\s*$", ln)
                if m:
                    flush()
                    job = m.group(1)
                    hast = False
                    continue
                if re.match(r"^    timeout-minutes:", ln):
                    hast = True
        flush()
    assert not bad, bad
