"""Branch-filtered push/PR gates must include the default branch.

Release Readiness was wired only to p36/release-0.3.0/jarvis-0.4.0 --
branches that no longer receive work -- so the sole wiring of
verify_readiness.py --full never fired on main, the branch every
backlog batch actually lands on. A gate that cannot trigger is
silently green forever, worse than red. Any workflow that filters
push/pull_request by branch must list main (tag-only release paths
and unfiltered triggers are exempt by construction).
"""
import pathlib
import re

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"
BRANCHES = re.compile(r"^\s+branches:\s*(.*)$")
ITEM = re.compile(r"^\s+-\s+['\"]?([^'\"#\s]+)")


def _branch_filters():
    found = []
    for path in sorted(WF.glob("*.yml")):
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            m = BRANCHES.match(line)
            if not m:
                continue
            rest = m.group(1).strip()
            if rest.startswith("["):
                names = re.findall(r"['\"]([^'\"]+)['\"]", rest)
            elif rest:
                names = [rest.strip("'\"")]
            else:
                names = []
                for nxt in lines[i + 1:]:
                    im = ITEM.match(nxt)
                    if not im:
                        break
                    names.append(im.group(1))
            found.append((path.name, i + 1, names))
    return found


def test_branch_filtered_gates_include_main():
    found = _branch_filters()
    assert found, "no branch filters found; scan is broken"
    bad = [f"{f}:{n}: {names}" for f, n, names in found
           if names and "main" not in names and "**" not in names]
    assert bad == []
