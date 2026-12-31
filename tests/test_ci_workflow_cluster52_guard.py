"""Security-gate summary must run on the publishing pipeline too.

ci.yml's security job ends with the unified hard gate
(scripts/security_gate.py --hard --self-test-fake-secret: bandit /
pip-audit / gitleaks / zizmor verdicts plus the fake-secret self-test,
missing tool = red). ci.yml triggers on main pushes only; ci-cd.yml
publishes the image on a v* tag push and its security job ran the
individual scanners but never the unified gate -- so the zizmor
workflow audit and the fake-secret self-test never ran on the exact
commit being published, and a missing/renamed scanner tool there
would read as silence, not red. Both twins now carry the summary
step (if: always(), ci38) and its report upload.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"


def _security_job_steps(name):
    text = (WF / name).read_text(encoding="utf-8")
    m = re.search(r"(?m)^  security:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)",
                  text, re.S)
    assert m, f"{name}: no security job"
    steps = re.split(r"(?m)^      - ", m.group(1))[1:]
    assert steps, f"{name}: security job has no steps"
    return steps


def test_security_gate_summary_in_both_twins():
    assert len(list(WF.glob("*.yml"))) >= 18, "workflow census shrank"
    for name in ("ci.yml", "ci-cd.yml"):
        gates = [s for s in _security_job_steps(name)
                 if s.startswith("name: Security gate summary")]
        assert len(gates) == 1, f"{name}: summary steps={len(gates)}"
        gate = gates[0]
        assert re.search(r"(?m)^        if: always\(\)", gate), (
            f"{name}: summary lacks if: always(); a red scanner "
            "would skip the unified verdict (ci38)")
        assert "scripts/security_gate.py --hard" in gate
        assert "--self-test-fake-secret" in gate, (
            f"{name}: fake-secret self-test dropped; a dead scanner "
            "would read green")


def test_security_gate_report_uploaded_in_both_twins():
    for name in ("ci.yml", "ci-cd.yml"):
        ups = [s for s in _security_job_steps(name)
               if s.startswith("name: Upload Security Gate Report")]
        assert len(ups) == 1, f"{name}: report uploads={len(ups)}"
        assert re.search(r"(?m)^        if: always\(\)", ups[0])
        assert "name: security-gate-report" in ups[0]
        assert "overwrite: true" in ups[0]
