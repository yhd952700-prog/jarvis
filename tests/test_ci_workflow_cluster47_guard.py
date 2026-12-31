"""Security scanners must not skip each other (ci38 twin gap).

ci.yml's security job carries `if: always()` on every scanner step
(ci38: one scanner red must not skip the rest). ci-cd.yml's security
job runs the same Bandit/pip-audit/Gitleaks trio and claims the same
hardness in its comment, but none of its scanner steps had the
condition: the first red scanner (or a red security-test step)
silently skipped every later scanner, so a tag-push run could report
one finding while never running the other two gates at all. Both
twins' scanner steps must carry `if: always()`.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"

SCANNERS = ("Bandit security gate", "pip-audit", "Gitleaks")


def _security_job_steps(name):
    text = (WF / name).read_text(encoding="utf-8")
    m = re.search(r"(?m)^  security:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)",
                  text, re.S)
    assert m, f"{name}: no security job"
    body = m.group(1)
    steps = re.split(r"(?m)^      - ", body)[1:]
    assert steps, f"{name}: security job has no steps"
    return steps


def test_security_scanners_never_skip_each_other():
    for name in ("ci.yml", "ci-cd.yml"):
        found = 0
        for step in _security_job_steps(name):
            first = step.splitlines()[0] if step.splitlines() else ""
            if any(s in first for s in SCANNERS) and "Upload" not in first:
                found += 1
                assert re.search(r"(?m)^        if: always\(\)", step), (
                    f"{name}: scanner step {first!r} lacks if: always(); "
                    "one red scanner would skip the rest (ci38)")
        assert found >= 3, f"{name}: expected >=3 scanner steps, got {found}"
