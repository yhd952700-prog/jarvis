"""ci-cd image tags must cover the events that trigger the workflow.

ci-cd triggers only on workflow_dispatch and v* tag pushes, but its
docker/metadata-action rules were branch/pr/sha/latest-on-default-
branch: on a release tag push no rule fires except type=sha, so the
published image got only a sha-xxxx tag -- no version tag, and
flavor latest=auto never fired either (it needs a ref-tag or semver
rule). Consumers pulling :vX.Y.Z or :latest got a stale image or
nothing while the release job reported green. The pr rule was dead
weight: this workflow has no pull_request trigger.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CICD = ROOT / ".github" / "workflows" / "ci-cd.yml"


def _text():
    return CICD.read_text()


def _tag_rules(text):
    m = re.search(r"(?m)^          tags: \|\n((?:            .+\n)+)", text)
    assert m, "metadata-action tags block not found"
    return [line.strip() for line in m.group(1).splitlines() if line.strip()]


def test_tag_push_produces_a_version_tag():
    text = _text()
    assert re.search(r"(?m)^    tags: \['v\*'\]", text), "v* tag trigger gone"
    rules = _tag_rules(text)
    assert any(
        r.startswith("type=ref,event=tag") or r.startswith("type=semver")
        for r in rules
    ), f"no tag-event metadata rule, release push tags only sha: {rules}"


def test_no_dead_event_rules():
    text = _text()
    rules = _tag_rules(text)
    if not re.search(r"(?m)^  pull_request:", text):
        assert not any("event=pr" in r for r in rules), (
            "event=pr rule but workflow never triggers on pull_request"
        )
