"""Every npm manifest with real deps must be Dependabot-covered.

dependabot.yml claimed its directories were verified against the tree,
but three package.json files with dependencies had no npm entry: the
shipped Activepieces runtime subprocess, the OpenClaw TS runtime
workspace root, and the EAP click-through package. Their deps never
got update PRs. Vendored sources (vendor/) ride their workspace
root's lockfile and node_modules is never a manifest authority.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
NPM_DIR = re.compile(r"package-ecosystem: npm\s*\n\s+directory: (\S+)")
SKIP = {"node_modules", "vendor", ".git"}


def _npm_dirs():
    text = (ROOT / ".github/dependabot.yml").read_text()
    return set(NPM_DIR.findall(text))


def _manifests():
    found = []
    for path in ROOT.rglob("package.json"):
        rel = path.relative_to(ROOT)
        if SKIP & set(rel.parts):
            continue
        data = json.loads(path.read_text())
        deps = {**(data.get("dependencies") or {}),
                **(data.get("devDependencies") or {})}
        if deps:
            found.append("/" + rel.parent.as_posix()
                         if rel.parent != pathlib.Path(".") else "/")
    return found


def test_npm_manifests_with_deps_are_dependabot_covered():
    covered = _npm_dirs()
    assert covered, "no npm dependabot entries; scan is broken"
    bad = [d for d in _manifests() if d not in covered]
    assert bad == []


def test_dependabot_npm_directories_hold_a_manifest():
    bad = [d for d in _npm_dirs()
           if not (ROOT / d.lstrip("/") / "package.json").exists()]
    assert bad == []
