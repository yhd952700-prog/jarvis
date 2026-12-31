"""Workflow cluster67: SARIF upload turned fork PRs red.

66 batches hardened permissions, timeouts, SHA pins, caches,
toolchains, the release builder, Maven plugin goals and npm
lifecycle scripts. The ci.yml security job is blocking and runs on
pull_request with ``security-events: write`` for its Trivy SARIF
upload -- but a fork PR's GITHUB_TOKEN is forced read-only, so the
write is never granted there and the upload step fails, turning
the whole security gate red even when every scanner passed. The
codeql twin dodges this only because its job is continue-on-error;
scorecard never triggers on pull_request.

Rule: every upload-sarif step in a pull_request-triggered workflow
must either sit in a continue-on-error job, carry the fork guard
in its ``if:``, or be continue-on-error itself. The ci.yml
security upload keeps no continue-on-error, so a real upload
breakage on push / same-repo PRs still fails loudly.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
FORK_GUARD = "github.event.pull_request.head.repo.fork != true"


def _upload_sarif_steps():
    files = sorted(WF.glob("*.yml"))
    assert len(files) >= 18, "workflow census shrank"
    found = []
    for path in files:
        doc = yaml.safe_load(path.read_text())
        triggers = doc.get(True) or doc.get("on") or {}
        pr_triggered = isinstance(triggers, dict) and "pull_request" in triggers
        for job_name, job in (doc.get("jobs") or {}).items():
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                uses = str(step.get("uses") or "")
                # codeql-action/analyze uploads SARIF itself
                # (upload input defaults true), same write need.
                if "upload-sarif" in uses or "codeql-action/analyze" in uses:
                    found.append((path.name, job_name, pr_triggered, job, step))
    return found


def test_pr_triggered_sarif_uploads_survive_fork_tokens():
    found = _upload_sarif_steps()
    assert len(found) >= 3, "upload-sarif census shrank"
    pr_found = [f for f in found if f[2]]
    assert pr_found, "no pull_request-triggered upload-sarif left to guard"
    offenders = []
    for name, job_name, _pr, job, step in pr_found:
        if job.get("continue-on-error") is True:
            continue
        if step.get("continue-on-error") is True:
            continue
        if FORK_GUARD in str(step.get("if") or ""):
            continue
        offenders.append((name, job_name, step.get("name")))
    assert not offenders, (
        "upload-sarif in a blocking pull_request job without a fork "
        f"guard fails on fork PRs (read-only token): {offenders}"
    )


def test_ci_security_sarif_upload_is_fork_guarded_not_masked():
    found = [
        step for name, job_name, _pr, _job, step in _upload_sarif_steps()
        if name == "ci.yml" and job_name == "security"
    ]
    assert len(found) == 1, "ci.yml security upload-sarif step vanished"
    step = found[0]
    assert FORK_GUARD in str(step.get("if") or "")
    assert "always()" in str(step.get("if") or "")
    assert step.get("continue-on-error") is not True, (
        "continue-on-error would mask real SARIF upload breakage "
        "on push / same-repo PRs"
    )
