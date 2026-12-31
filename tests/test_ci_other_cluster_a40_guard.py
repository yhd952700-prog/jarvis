"""Other cluster a40 guard: stale-shape guards follow the real surface.

CI 52942131630 FAILED303: the lint guards matched the old bare
"flake8 tests/ scripts/" substring after CI moved to a hash-pinned
isolated flake8 binary with a wider tree list, the five-pages guard
still asserted the pre-rebuild bundle (mounts absent) after the
islands bundle was rebuilt into both twin trees, and the draft-UI
guard still asserted zero /v1/ in the secondary chunk after the
five islands were truly wired to call the backend from it. Each
face is pinned to the measured current shape so drift either way
(new path in chunk, mount dropping out of a bundle, flake8 line
losing tests/scripts coverage) goes red again.
"""
import collections
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOUNTS = ("mountAppsIsland", "mountSkillRunIsland",
          "mountToolsRunIsland", "mountChannelsIsland",
          "mountMemoryIsland")


def test_ci_flake8_invocation_shape_covers_tests_scripts_src():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(
        encoding="utf-8")
    fe9 = [ln for ln in ci.splitlines()
           if re.search(r'flake8"?\s+tests/\s+scripts/(?=\s)', ln)
           and "--select=F,E9" in ln]
    assert len(fe9) >= 2, fe9
    full = [ln for ln in ci.splitlines()
            if re.search(r'flake8"?\s+src/', ln)
            and "--select=E,F,W" in ln]
    assert len(full) == 2, full


def test_five_mounts_ship_in_both_bundles_host_calls_only_apps():
    host = (ROOT / "ui2-clean" / "index.html").read_text(
        encoding="utf-8")
    secondary = (ROOT / "ui2-clean" / "assets"
                 / "secondary-islands.js").read_text(encoding="utf-8")
    for mount in MOUNTS:
        assert re.search(r"\b" + mount + r"\b", host), mount
        assert re.search(r"\b" + mount + r"\b", secondary), mount
    called = [m for m in MOUNTS if ("." + m + "(") in host]
    assert called == ["mountAppsIsland"], called


def test_secondary_chunk_backend_paths_exactly_registered():
    secondary = (ROOT / "ui2-workbench" / "assets"
                 / "secondary-islands.js").read_text(encoding="utf-8")
    assert collections.Counter(re.findall(
        r"/v1/[A-Za-z0-9_./${}?=&-]*", secondary)) == {
        "/v1/channels/": 4, "/v1/memory/entries/": 2,
        "/v1/skills/": 2, "/v1/skills/approvals/": 2,
        "/v1/memory/entries?limit=100&q=": 1,
        "/v1/memory/entries": 1, "/v1/channels": 1,
        "/v1/skills": 1, "/v1/text-tools/catalog": 1,
        "/v1/text-tools/run/": 1}
