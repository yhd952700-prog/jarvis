"""zizmor cache-poisoning guard (2026-12-26 rescan, baseline 7 -> 0).

zizmor 1.33.1 flagged 7 cache-poisoning findings, all on publishing
surfaces: ci-cd.yml setup-uv x3, release-readiness.yml setup-uv x2,
windows-installer.yml setup-node x1 + setup-go x1. Omitting the cache
input enables caching for those action versions, so a poisoned cache
could flow into a published image/installer. All are now explicitly
disabled; the docker build-push gha cache on the release image and the
frontend npm cache in ci.yml were removed in the same round.

Registered retention (not flagged, reasoned): setup-go cache in ci.yml
and dual-engine-contract.yml stays enabled -- neither workflow publishes
artifacts, and Go module downloads are integrity-checked against go.sum
and the checksum database. If either workflow ever gains a publishing
step, disable its cache in the same change.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows"
PUBLISHING = ("ci-cd.yml", "release-readiness.yml", "windows-installer.yml")


def _steps(text, action):
    """Yield the with-block text following each uses of `action`."""
    for m in re.finditer(r"uses:\s*" + re.escape(action) + r"@\S+[^\n]*\n", text):
        rest = text[m.end():]
        nxt = re.search(r"\n\s*- (name|uses):", rest)
        yield rest[:nxt.start()] if nxt else rest


def test_publishing_workflows_disable_setup_caches():
    for name in PUBLISHING:
        text = (WF / name).read_text()
        for block in _steps(text, "astral-sh/setup-uv"):
            assert "enable-cache: false" in block, f"{name}: setup-uv cache on"
        for block in _steps(text, "actions/setup-node"):
            assert "package-manager-cache: false" in block, \
                f"{name}: setup-node cache on"
        for block in _steps(text, "actions/setup-go"):
            assert "cache: false" in block, f"{name}: setup-go cache on"


def test_no_gha_docker_cache_or_npm_cache():
    for wf in sorted(WF.glob("*.yml")):
        text = wf.read_text()
        assert "type=gha" not in text, f"{wf.name}: docker gha cache"
        assert "cache: npm" not in text, f"{wf.name}: npm cache"
