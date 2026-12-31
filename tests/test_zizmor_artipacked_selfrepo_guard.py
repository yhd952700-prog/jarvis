"""zizmor artipacked/self-repository guard (2026-12-26, 32+19 -> 0).

artipacked: every actions/checkout step must set
persist-credentials: false. No job in this repo pushes, fetches, or
uses submodules after checkout (windows-installer only does a local
`git worktree add`), so persisted credentials only widen the leak
surface if a later step uploads artifacts. The ci.yml test job's
whole-workspace `upload-artifact path: .` was narrowed to the named
gate-contract junit report in the same change.

self-repository: the CRITICAL-5 watchdog composite action is
referenced as $/.github/actions/ci-gate-watchdog (pristine copy from
the workflow commit) instead of ./.github/... (workspace copy a
preceding step could have modified). The $/ syntax still needs its
first post-sync CI run to prove runner support; if that run fails on
the watchdog step, revert to ./ and register the suppression reason
instead of forcing it.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows"


def _checkout_blocks(text):
    """Yield the step text following each actions/checkout uses line."""
    for m in re.finditer(r"uses:\s*actions/checkout@\S+[^\n]*\n", text):
        rest = text[m.end():]
        nxt = re.search(r"\n\s*- (name|uses):", rest)
        yield rest[:nxt.start()] if nxt else rest


def test_all_checkouts_disable_persisted_credentials():
    total = 0
    for wf in sorted(WF.glob("*.yml")):
        for block in _checkout_blocks(wf.read_text()):
            total += 1
            assert "persist-credentials: false" in block, \
                f"{wf.name}: checkout persists credentials"
    assert total >= 41, f"checkout count dropped unexpectedly: {total}"


def test_no_whole_workspace_artifact_upload():
    for wf in sorted(WF.glob("*.yml")):
        text = wf.read_text()
        assert not re.search(r"path:\s*\.\s*$", text, re.M), \
            f"{wf.name}: whole-workspace artifact upload"


def test_watchdog_uses_self_repository_reference():
    total = 0
    for wf in sorted(WF.glob("*.yml")):
        text = wf.read_text()
        assert "uses: ./.github/actions/" not in text, \
            f"{wf.name}: local composite action reference"
        total += text.count("uses: $/.github/actions/ci-gate-watchdog")
    assert total >= 19, f"watchdog count dropped unexpectedly: {total}"
