"""Scheduled workflows never overlap; artifacts expire (cluster5).

Ten scheduled workflows had no concurrency group: a manual dispatch
(or a push, for the four that also trigger on push/PR) could run a
second full copy beside the scheduled one, burning runners and
racing on shared state. Pure schedule/dispatch workflows queue
(cancel-in-progress: false, multiuser precedent); schedule+push/PR
workflows cancel the superseded run (cluster4 gate precedent).

Fourteen upload-artifact steps had no retention-days, inheriting
the 90-day default for scan reports and screenshots nobody reads
after the week; the ci-artifacts precedent is 7 days.
"""
import pathlib
import re

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"

QUEUE_WORKFLOWS = (
    "deployed-stack-verification.yml",
    "first-run-e2e.yml",
    "fuzzing.yml",
    "mirror-liveness.yml",
    "scancode.yml",
    "verify_metrics_persist.yml",
)
CANCEL_WORKFLOWS = (
    "codeql.yml",
    "scorecard.yml",
    "supply-chain-audit.yml",
    "whitehat-trigger73.yml",
)


def _concurrency_body(text):
    block = re.search(r"^concurrency:\n((?:  .+\n)+)", text, re.M)
    return block.group(1) if block else None


def test_scheduled_workflows_have_concurrency():
    bad = []
    for name, want in [(n, "false") for n in QUEUE_WORKFLOWS] + [
        (n, "true") for n in CANCEL_WORKFLOWS
    ]:
        body = _concurrency_body((WF / name).read_text())
        if body is None:
            bad.append(f"{name}:no-concurrency")
            continue
        if "github.ref" not in body:
            bad.append(f"{name}:group-not-ref-scoped")
        if not re.search(rf"cancel-in-progress:\s*{want}\b", body):
            bad.append(f"{name}:cancel-not-{want}")
    assert not bad, bad


def test_every_artifact_upload_sets_retention():
    bad = []
    for path in sorted(WF.glob("*.yml")):
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            if "uses: actions/upload-artifact@" not in line:
                continue
            indent = len(line) - len(line.lstrip())
            block = []
            for nxt in lines[i + 1:]:
                if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent - 2:
                    break
                block.append(nxt)
            if not any("retention-days:" in b for b in block):
                bad.append(f"{path.name}:{i + 1}")
    assert not bad, bad
