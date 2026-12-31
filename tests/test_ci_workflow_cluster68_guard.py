"""Workflow cluster68: branch protection drifted from the job names.

67 batches hardened the workflows themselves, but the platform-side
main branch protection still required ``Run Tests (shard N of 12)``
long after the test matrix became 32 shards. Those contexts never
report again, so no pull request could ever satisfy protection --
the gate looked strict and was simply dead, while admin direct
pushes (the exit line's merge-tree batches) bypassed it entirely.

Protection was reset via the GitHub API on 2026-12-31 to the 47
current ci.yml contexts (32 test shards + 15 gate jobs), with
enforce_admins left off so the exit channel is not locked, and
force-pushes/deletions refused. This guard pins the checked-in
registry (``.github/branch-protection-required-checks.json``) to
the ci.yml job display names, expanding the test matrix, so a job
rename or shard-count change reds here and forces the registry
and the platform protection to move in the same batch.
"""
import json
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
REGISTRY = ROOT / ".github" / "branch-protection-required-checks.json"
CI = ROOT / ".github" / "workflows" / "ci.yml"


def _ci_contexts():
    doc = yaml.safe_load(CI.read_text())
    jobs = doc.get("jobs") or {}
    assert len(jobs) >= 16, "ci.yml job census shrank"
    contexts = []
    for job in jobs.values():
        name = str(job.get("name") or "")
        assert name, "ci.yml job without a display name"
        matrix = ((job.get("strategy") or {}).get("matrix") or {})
        shards = matrix.get("shard")
        if shards and "${{ matrix.shard }}" in name:
            for shard in shards:
                contexts.append(
                    name.replace("${{ matrix.shard }}", str(shard))
                )
        else:
            assert "${{" not in name, f"unexpanded matrix name: {name}"
            contexts.append(name)
    return contexts


def test_registry_matches_ci_job_names():
    registry = json.loads(REGISTRY.read_text())
    required = registry["required_status_checks"]
    assert len(required) >= 47, "required-check census shrank"
    assert len(required) == len(set(required)), "duplicate contexts"
    assert sorted(required) == sorted(_ci_contexts()), (
        "branch-protection registry drifted from ci.yml job names; "
        "update the registry and the platform protection together"
    )


def test_exit_channel_and_hard_refusals_pinned():
    registry = json.loads(REGISTRY.read_text())
    # Admin direct push is the exit line's merge-tree channel; turning
    # enforce_admins on would lock big-batch pushes behind checks
    # that only report after the push lands.
    assert registry["enforce_admins"] is False
    assert registry["allow_force_pushes"] is False
    assert registry["allow_deletions"] is False
    assert registry["branch"] == "main"
    # No stale shard-count contexts may creep back in.
    for context in registry["required_status_checks"]:
        match = re.search(r"\(shard \d+ of (\d+)\)", context)
        if match:
            assert match.group(1) == "32", context
