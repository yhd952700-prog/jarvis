"""Paths-filtered workflows must trigger on edits to themselves.

doc-lint filtered push/pull_request by 26 paths but never listed
.github/workflows/doc-lint.yml, so a change to the workflow itself
(a broken step, a dropped path, a bad pin) landed without the gate
ever running; the breakage only surfaced red on some later unrelated
docs push. Every sibling paths-filtered workflow (dual-engine,
skillspector, supply-chain, whitehat) already lists itself. Any
paths: block must contain the workflow's own path, or a glob that
covers .github/workflows/.
"""
import pathlib
import re

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"
PATHS = re.compile(r"^(\s+)paths:\s*(.*)$")
ITEM = re.compile(r"^\s+-\s+['\"]?([^'\"#\s]+)")


def _paths_blocks():
    found = []
    for path in sorted(WF.glob("*.yml")):
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            m = PATHS.match(line)
            if not m:
                continue
            indent, rest = len(m.group(1)), m.group(2).strip()
            if rest.startswith("["):
                names = re.findall(r"['\"]([^'\"]+)['\"]", rest)
            else:
                names = []
                for nxt in lines[i + 1:]:
                    if nxt.strip() and not nxt.startswith(" " * (indent + 1)):
                        break
                    im = ITEM.match(nxt)
                    if im:
                        names.append(im.group(1))
            found.append((path.name, i + 1, names))
    return found


def _covers_self(fname, names):
    own = f".github/workflows/{fname}"
    return any(
        n == own or n in (".github/workflows/**", ".github/**", "**")
        for n in names
    )


def test_paths_filtered_workflows_include_themselves():
    found = _paths_blocks()
    assert found, "no paths: blocks found; scan is broken"
    bad = [f"{f}:{n}" for f, n, names in found
           if names and not _covers_self(f, names)]
    assert bad == []
