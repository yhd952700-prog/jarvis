"""frontend-gates-fix9: node_modules path refs must be declared deps.

vite.monaco.config.ts aliases Monaco's vendored DOMPurify to
node_modules/dompurify/dist/purify.es.mjs, but dompurify was declared
nowhere in package.json -- only pinned via overrides, present in the
lock solely as monaco-editor's transitive dependency (3.4.17 forced
to 3.5.0). A monaco-editor upgrade that drops or moves that transitive
dep leaves `npm ci` green and build:monaco broken, and the shipped
monaco chunk bundles DOMPurify (MPL-2.0 OR Apache-2.0) with no NOTICE
entry. Every node_modules/<pkg> path referenced from frontend src,
build scripts or vite configs must be a declared runtime dependency,
an overrides pin on a declared dep must match the locked version, and
the lock root must mirror package.json.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE_MODULES_RE = re.compile(r"node_modules/(@[^/\"']+/[^/\"']+|[^/\"']+)")


def _referenced_packages():
    refs = {}
    paths = sorted((ROOT / "frontend/src").rglob("*"))
    paths += sorted((ROOT / "frontend/scripts").rglob("*"))
    paths += sorted((ROOT / "frontend").glob("vite.*.config.ts"))
    for path in paths:
        if path.suffix not in (".ts", ".tsx", ".js", ".mjs"):
            continue
        for match in NODE_MODULES_RE.finditer(path.read_text(errors="ignore")):
            refs.setdefault(match.group(1), []).append(
                str(path.relative_to(ROOT))
            )
    return refs


def test_frontend_node_modules_refs_are_declared_runtime_deps():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    runtime = set(pkg.get("dependencies", {}))
    undeclared = {
        name: files
        for name, files in _referenced_packages().items()
        if name not in runtime
    }
    assert undeclared == {}, (
        f"node_modules path refs not in dependencies: {undeclared}"
    )


def test_frontend_overrides_match_declared_and_locked_versions():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    for name, pinned in pkg.get("overrides", {}).items():
        declared = pkg.get("dependencies", {}).get(name)
        if declared is None:
            continue
        locked = lock["packages"][f"node_modules/{name}"]["version"]
        assert declared == pinned == locked, (
            f"override {name}: declared {declared}, "
            f"pinned {pinned}, locked {locked}"
        )
    lock_root = lock["packages"][""]
    assert lock_root.get("dependencies", {}) == pkg.get("dependencies", {})
    assert lock_root.get("devDependencies", {}) == pkg.get(
        "devDependencies", {}
    )
