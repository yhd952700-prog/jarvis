"""Workflow paths filters must point at paths that exist.

doc-lint.yml carried 'apps/**/*.md' and 'libs/**/*.md' in both its
push and pull_request paths blocks, but neither directory exists in
the tree: those entries can never match, so the filter silently
promised coverage it never delivered (the same dead-trigger class as
the old LiuHao-O tree). Every paths/paths-ignore entry in every
workflow must have a static prefix that exists in the repo.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
PATHS_HEAD = re.compile(r"^(\s*)paths(?:-ignore)?:\s*$")
ENTRY = re.compile(r"^\s*-\s*['\"]?([^'\"]+?)['\"]?\s*$")


def _path_entries():
    for wf in sorted(WORKFLOWS.glob("*.yml")):
        in_paths = False
        for line in wf.read_text().splitlines():
            if PATHS_HEAD.match(line):
                in_paths = True
                continue
            if in_paths:
                m = ENTRY.match(line)
                if m and not line.strip().startswith("#"):
                    yield wf.name, m.group(1)
                elif line.strip() and not line.strip().startswith("#"):
                    in_paths = False


def _static_prefix(pattern):
    prefix = re.split(r"[*?\[]", pattern)[0]
    if "/" in prefix and not prefix.endswith("/"):
        # glob inside the last segment: check its parent directory
        prefix = prefix.rsplit("/", 1)[0]
    return prefix.rstrip("/")


def test_workflow_paths_filters_exist():
    entries = list(_path_entries())
    assert entries, "no paths entries found; scan is broken"
    def _exists(pat):
        prefix = _static_prefix(pat)
        if not prefix:
            return True
        if (ROOT / prefix).exists():
            return True
        # Root-level glob (docker-compose*.yml): static prefix is a
        # filename stem, existence means the glob matches a file.
        return "/" not in pat and bool(list(ROOT.glob(pat)))

    bad = [f"{name}: {pat}" for name, pat in entries
           if not _exists(pat)]
    assert bad == []
