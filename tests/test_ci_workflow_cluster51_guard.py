"""Trivy hard gate must run on the publishing pipeline too (twin gap).

ci.yml's security job runs a blocking Trivy HIGH/CRITICAL filesystem
gate, but ci.yml triggers on main pushes only. ci-cd.yml -- the
workflow that actually publishes the image on a v* tag push -- ran
Bandit/pip-audit/Gitleaks and claimed the same hardness, yet had no
Trivy step at all: a tagged commit could publish without the
HIGH/CRITICAL gate ever running on it. Both twins now carry the gate
with the same pinned image and .trivyignore baseline, and every
Trivy step carries `if: always()` so one red scanner (or a red
SARIF collection) cannot skip the gate verdict (ci38).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
TRIVY_IMAGE = ("aquasec/trivy:0.77.0@sha256:"
               "6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36")


def _security_job_steps(name):
    text = (WF / name).read_text(encoding="utf-8")
    m = re.search(r"(?m)^  security:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)",
                  text, re.S)
    assert m, f"{name}: no security job"
    steps = re.split(r"(?m)^      - ", m.group(1))[1:]
    assert steps, f"{name}: security job has no steps"
    return steps


def test_trivy_gate_present_and_always_in_both_twins():
    assert len(list(WF.glob("*.yml"))) >= 18, "workflow census shrank"
    for name in ("ci.yml", "ci-cd.yml"):
        gates = [s for s in _security_job_steps(name)
                 if s.startswith("name: Trivy HIGH/CRITICAL gate")]
        assert len(gates) == 1, f"{name}: Trivy gate steps={len(gates)}"
        gate = gates[0]
        assert re.search(r"(?m)^        if: always\(\)", gate), (
            f"{name}: Trivy gate lacks if: always(); a red scanner "
            "would skip the HIGH/CRITICAL verdict (ci38)")
        assert TRIVY_IMAGE in gate, f"{name}: Trivy image pin drifted"
        assert "--severity HIGH,CRITICAL" in gate
        assert "--exit-code 1" in gate, f"{name}: Trivy gate not blocking"
        assert "--ignorefile .trivyignore" in gate


def test_ci_trivy_collection_also_always():
    steps = [s for s in _security_job_steps("ci.yml")
             if s.startswith("name: Run Trivy")]
    assert len(steps) == 1
    assert re.search(r"(?m)^        if: always\(\)", steps[0])
