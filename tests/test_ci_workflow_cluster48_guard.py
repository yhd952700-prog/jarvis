"""Workflow cluster48 guard: secrets only at step level.

mirror-liveness carried DOCKERHUB_USERNAME/TOKEN in job-level env, so
every step (checkout, setup-python, upload-artifact) inherited the
credentials although only the probe step reads them. first-run-e2e
already scopes its key to the steps that use it. Secrets must be
referenced only inside a step (step env / with:), never in
workflow-level or job-level env where unrelated steps inherit them.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows"


def _job_or_workflow_env_secret_lines(text):
    """Lines assigning secrets.* at indent <= 6 (workflow/job env)."""
    bad = []
    for line in text.splitlines():
        if "secrets." not in line:
            continue
        stripped = line.lstrip(" ")
        if stripped.startswith("#"):
            continue
        indent = len(line) - len(stripped)
        if indent <= 6 and re.match(r"[A-Za-z_][A-Za-z0-9_]*:", stripped):
            bad.append(line.strip())
    return bad


def test_no_secrets_in_workflow_or_job_env():
    workflows = sorted(WF.glob("*.yml"))
    assert len(workflows) >= 18, "workflow census shrank"
    total_refs = 0
    for wf in workflows:
        text = wf.read_text()
        total_refs += text.count("secrets.")
        bad = _job_or_workflow_env_secret_lines(text)
        assert not bad, f"{wf.name}: secret in workflow/job env: {bad}"
    assert total_refs >= 5, "secret census shrank; guard would go vacuous"


def test_mirror_probe_step_carries_dockerhub_secrets():
    text = (WF / "mirror-liveness.yml").read_text()
    probe = text.split("Probe every pinned image manifest", 1)[1]
    probe = probe.split("\n      - name:", 1)[0]
    assert "secrets.DOCKERHUB_USERNAME" in probe
    assert "secrets.DOCKERHUB_TOKEN" in probe
