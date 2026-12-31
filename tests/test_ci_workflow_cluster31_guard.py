"""ci-cd publish/deploy jobs are gated on signing-pipeline.

signing-pipeline proves sign+verify fail-stop (unsigned/tampered/
missing-cert must stop), but no job consumed it: build needed only
[test, security] and pushed the GHCR image in parallel with signing,
and deploy-staging/production chained off build alone. A red signing
job therefore could not stop the image publish or either deploy --
the signing gate guarded nothing downstream. Pin every publish/deploy
job to need signing-pipeline directly, with a CRITICAL-5 watchdog per
job so a failed/skipped signing job fails them loudly instead of
silently skipping (their if: always() form).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CICD = ROOT / ".github" / "workflows" / "ci-cd.yml"
PUBLISH_JOBS = ("build", "deploy-staging", "deploy-production")


def _job_block(text, name):
    jobs = text.split("\njobs:\n", 1)[1]
    block = re.split(rf"^  {re.escape(name)}:\s*$", jobs, flags=re.M)[1]
    return re.split(r"^  [A-Za-z0-9_-]+:\s*$", block, flags=re.M)[0]


def _needs(block):
    m = re.search(r"^    needs: (.+?)\s*$", block, re.M)
    assert m, "job must declare needs"
    raw = m.group(1).strip().strip("[]")
    return {n.strip() for n in raw.split(",") if n.strip()}


def test_publish_and_deploy_jobs_need_signing_pipeline():
    text = CICD.read_text()
    for name in PUBLISH_JOBS:
        needs = _needs(_job_block(text, name))
        assert "signing-pipeline" in needs, (
            f"{name} needs {sorted(needs)} without signing-pipeline; "
            "a red signing job cannot stop this publish/deploy job"
        )


def test_publish_and_deploy_jobs_watchdog_signing_pipeline():
    text = CICD.read_text()
    for name in PUBLISH_JOBS:
        block = _job_block(text, name)
        assert "needs.signing-pipeline.result" in block, (
            f"{name} has no CRITICAL-5 watchdog on signing-pipeline; "
            "its failure would silently skip, not fail, this job"
        )
