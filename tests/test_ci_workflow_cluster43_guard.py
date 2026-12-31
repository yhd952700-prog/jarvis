"""Workflow cluster43 guard: artifact uploads must survive a re-run.

upload-artifact v4+ artifacts are immutable and a name is unique per
run. All 21 upload steps lacked ``overwrite: true``, so re-running a
failed job (or all jobs) hit the first attempt's artifact and failed
with 409 Conflict at the upload step -- the evidence steps use
``if: always()``, so they uploaded on attempt one even when the job
went red, and the re-run could never go green past its own upload.

overwrite is only safe because names are already unique per workflow
(matrix legs carry the shard in the name, or the step is pinned to a
single leg); the second test pins that, so overwrite can never mask
a matrix race where legs delete each other's artifacts.
"""
from __future__ import annotations

import collections
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def _uploads():
    """(workflow, job, job_dict, step) for every upload-artifact step."""
    found = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        for job_name, job in (data.get("jobs") or {}).items():
            for step in (job or {}).get("steps") or []:
                if isinstance(step, dict) and "upload-artifact@" in str(
                        step.get("uses") or ""):
                    found.append((path.name, job_name, job, step))
    return found


def test_every_upload_overwrites_its_own_artifact_on_rerun():
    uploads = _uploads()
    # Anti-delete floor: shrinking the upload surface must not pass
    # by having nothing left to check.
    assert len(uploads) >= 21, len(uploads)
    for workflow, job_name, _job, step in uploads:
        with_ = step.get("with") or {}
        assert with_.get("overwrite") is True, (
            workflow, job_name, with_.get("name"),
            "no overwrite: a re-run 409s on the first attempt's "
            "immutable artifact and the job can never go green")


def test_artifact_names_unique_per_workflow_no_matrix_race():
    by_workflow = collections.defaultdict(list)
    for workflow, job_name, job, step in _uploads():
        name = (step.get("with") or {}).get("name")
        assert name, (workflow, job_name, "unnamed upload")
        by_workflow[workflow].append(name)
        matrix = ((job.get("strategy") or {}).get("matrix"))
        if matrix and "${{ matrix." not in name:
            # Static name in a matrix job is only safe pinned to one
            # leg (ci.yml ci-artifacts is shard 0 only); otherwise
            # legs race and overwrite would delete each other's.
            assert "matrix." in str(step.get("if") or ""), (
                workflow, job_name, name,
                "static artifact name in a matrix job, not pinned "
                "to a single leg")
    for workflow, names in by_workflow.items():
        duplicates = [n for n, c in collections.Counter(names).items()
                      if c > 1]
        assert not duplicates, (workflow, duplicates)
