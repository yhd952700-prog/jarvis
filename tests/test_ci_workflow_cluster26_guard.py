"""Release workflows serialize publishing runs (ci-workflow-cluster26).

cluster4/5 gave every gate/scheduled workflow a concurrency group;
the two publishing workflows (ci-cd docker push, windows-installer
artifact) were left with none so a release is never cancelled. No
group at all also means no serialization: a dispatch and a tag push
(or two tags) run in parallel and the older build can finish last,
overwriting the ``latest`` image tag / installer artifact with the
stale release. Queue instead of cancel: one workflow-wide group
(not ref-scoped, so different tags still serialize) with
cancel-in-progress: false.
"""
import pathlib
import re

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"
RELEASE_WORKFLOWS = ("ci-cd.yml", "windows-installer.yml")


def _concurrency_body(text):
    block = re.search(r"^concurrency:\n((?:  .+\n)+)", text, re.M)
    return block.group(1) if block else None


def test_release_workflows_serialize_without_cancelling():
    bad = []
    for name in RELEASE_WORKFLOWS:
        body = _concurrency_body((WF / name).read_text())
        if body is None:
            bad.append(f"{name}:no-concurrency")
            continue
        if "github.workflow" not in body:
            bad.append(f"{name}:group-not-workflow")
        if "github.ref" in body:
            bad.append(f"{name}:group-ref-scoped-tags-race")
        if not re.search(r"cancel-in-progress:\s*false", body):
            bad.append(f"{name}:cancel-not-false")
    assert not bad, bad


def test_every_workflow_has_concurrency_group():
    missing = [p.name for p in sorted(WF.glob("*.yml"))
               if _concurrency_body(p.read_text()) is None]
    assert missing == []
