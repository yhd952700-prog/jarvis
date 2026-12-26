"""zizmor unpinned-uses baseline guard (2026-12-25).

All 115 tag-pinned actions were SHA-pinned (tag kept as trailing
comment); Dependabot github-actions keeps SHAs updated. Any new
workflow action must be a full 40-char SHA or a self-repository
$/.github/... action (pristine copy from the workflow commit;
local ./ references were replaced 2026-12-26, zizmor self-repository).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
USES = re.compile(r"uses:\s*(\S+)")


def test_all_workflow_actions_sha_pinned():
    bad = []
    for wf in sorted((ROOT / ".github/workflows").glob("*.yml")):
        for ref in USES.findall(wf.read_text()):
            if ref.startswith("$/.github/"):
                continue
            if not re.search(r"@[0-9a-f]{40}$", ref):
                bad.append(f"{wf.name}: {ref}")
    assert not bad, "unpinned actions:\n" + "\n".join(bad)
