"""frontend-gates-fix6: no phantom dependencies in frontend/src.

rich-text.tsx imports 14 highlight.js grammars directly, but highlight.js
was only a transitive dep of lowlight -- undeclared in package.json, so a
lowlight upgrade (or a non-hoisting install) breaks the frontend build.
Every bare import root under frontend/src must be declared, and the
package-lock root entry must mirror package.json exactly.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMPORT_RE = re.compile(
    r'^\s*(?:import|export)\s+(?:[^"\']*?\sfrom\s*)?["\']([^"\']+)["\']'
    r'|import\(\s*["\']([^"\']+)["\']\s*\)',
    re.M,
)


def _declared():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    return pkg, set(pkg.get("dependencies", {})) | set(pkg.get("devDependencies", {}))


def test_frontend_src_bare_imports_are_declared():
    _, declared = _declared()
    phantom = {}
    for path in sorted((ROOT / "frontend/src").rglob("*")):
        if path.suffix not in (".ts", ".tsx", ".js"):
            continue
        for match in IMPORT_RE.finditer(path.read_text(errors="ignore")):
            spec = match.group(1) or match.group(2)
            if spec.startswith((".", "/")):
                continue
            root = "/".join(spec.split("/")[:2]) if spec.startswith("@") else spec.split("/")[0]
            if root not in declared:
                phantom.setdefault(root, []).append(str(path.relative_to(ROOT)))
    assert phantom == {}, f"phantom frontend dependencies: {phantom}"


def test_frontend_lock_root_mirrors_package_json():
    pkg, _ = _declared()
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    lock_root = lock["packages"][""]
    assert lock_root.get("dependencies", {}) == pkg.get("dependencies", {})
    assert lock_root.get("devDependencies", {}) == pkg.get("devDependencies", {})
    # Declared highlight.js must be the version already locked/installed.
    locked = lock["packages"]["node_modules/highlight.js"]["version"]
    assert pkg["dependencies"]["highlight.js"] == locked


# ci-frontend-ui-cluster6: fix6 scanned only frontend/src; the vite
# configs and build scripts import packages too, and a phantom there
# breaks the build the same way. Node builtins are not dependencies.
_NODE_BUILTINS = {
    "assert", "buffer", "child_process", "crypto", "events", "fs",
    "http", "https", "module", "os", "path", "process", "stream",
    "url", "util", "zlib",
}


def test_frontend_build_bare_imports_are_declared():
    _, declared = _declared()
    phantom = {}
    paths = sorted((ROOT / "frontend").glob("vite.*.config.ts"))
    paths += sorted((ROOT / "frontend/scripts").glob("*.mjs"))
    assert paths, "no vite configs or build scripts found"
    for path in paths:
        for match in IMPORT_RE.finditer(path.read_text(errors="ignore")):
            spec = match.group(1) or match.group(2)
            if spec.startswith((".", "/")):
                continue
            root = "/".join(spec.split("/")[:2]) if spec.startswith("@") else spec.split("/")[0]
            if root.startswith("node:"):
                root = root[5:]
            if root not in declared and root not in _NODE_BUILTINS:
                phantom.setdefault(root, []).append(str(path.relative_to(ROOT)))
    assert phantom == {}, f"phantom frontend build dependencies: {phantom}"
