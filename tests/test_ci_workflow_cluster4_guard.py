"""Push/PR gate workflows cancel superseded runs (ci-workflow-cluster4).

Without a concurrency group every backlog batch push queues a full
stale run behind the previous head: runners burn on code nobody will
merge and the terminal state ci-watch waits for arrives hours late
(586 failure notifications, most on superseded heads). The five
push/PR gate workflows cancel the in-progress run for the same ref
when a newer head lands. Tag/dispatch release paths (ci-cd,
windows-installer) deliberately keep no cancel: a release build must
never be cancelled by a later tag.
"""
import pathlib
import re

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"

GATE_WORKFLOWS = (
    "ci.yml",
    "doc-lint.yml",
    "dual-engine-contract.yml",
    "release-readiness.yml",
    "skillspector.yml",
)


def test_gate_workflows_cancel_superseded_runs():
    bad = []
    for name in GATE_WORKFLOWS:
        text = (WF / name).read_text()
        block = re.search(r"^concurrency:\n((?:  .+\n)+)", text, re.M)
        if not block:
            bad.append(f"{name}:no-concurrency")
            continue
        body = block.group(1)
        if "github.ref" not in body:
            bad.append(f"{name}:group-not-ref-scoped")
        if not re.search(r"cancel-in-progress:\s*true", body):
            bad.append(f"{name}:cancel-not-true")
    assert not bad, bad
