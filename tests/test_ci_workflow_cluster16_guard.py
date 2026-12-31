"""One action, one pin: every workflow must pin the same SHA per action.

actions/setup-go was pinned at v6 in ci.yml, dual-engine-contract.yml and
windows-installer.yml but at v7.1.0 in supply-chain-audit.yml, so the
gate that audits the Go toolchain ran a newer setup action than the
gates that build with it, and a Dependabot bump landing in one file
left the others silently behind. Every other action already carries a
single SHA across all workflows; keep it that way.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
USES = re.compile(r"uses:\s*([A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+)@([0-9a-f]{40})\b")


def test_each_action_has_a_single_pin_across_workflows():
    pins = {}
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for action, sha in USES.findall(wf.read_text()):
            pins.setdefault(action, {}).setdefault(sha, []).append(wf.name)
    assert pins, "no pinned actions found; scan is broken"
    bad = {a: {s[:12]: f for s, f in shas.items()}
           for a, shas in pins.items() if len(shas) > 1}
    assert bad == {}, f"actions pinned at multiple SHAs: {bad}"
