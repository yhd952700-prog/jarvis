"""frontend-gates-fix7: runtime imports must be runtime dependencies.

src/sw.ts (the shipped service worker) imports five workbox-* packages,
but they were declared only in devDependencies and their lock entries were
flagged dev -- a production install (npm ci --omit=dev) cannot build the
service worker. Every bare import root under frontend/src must be in
dependencies (not devDependencies), and its lock entry must not be
dev-flagged. Build tooling (vite/esbuild/typescript/@types) stays dev.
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


def _src_bare_roots():
    roots = {}
    for path in sorted((ROOT / "frontend/src").rglob("*")):
        if path.suffix not in (".ts", ".tsx", ".js"):
            continue
        for match in IMPORT_RE.finditer(path.read_text(errors="ignore")):
            spec = match.group(1) or match.group(2)
            if spec.startswith((".", "/")):
                continue
            root = "/".join(spec.split("/")[:2]) if spec.startswith("@") else spec.split("/")[0]
            roots.setdefault(root, []).append(str(path.relative_to(ROOT)))
    return roots


def test_frontend_src_imports_are_runtime_dependencies():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    runtime = set(pkg.get("dependencies", {}))
    dev_only = {r: f for r, f in _src_bare_roots().items() if r not in runtime}
    assert dev_only == {}, f"src imports not in dependencies: {dev_only}"


def test_frontend_runtime_deps_not_dev_flagged_in_lock():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    flagged = [
        name
        for name in pkg.get("dependencies", {})
        if lock["packages"].get(f"node_modules/{name}", {}).get("dev")
    ]
    assert flagged == [], f"runtime deps dev-flagged in lock: {flagged}"
    lock_root = lock["packages"][""]
    assert lock_root.get("dependencies", {}) == pkg.get("dependencies", {})
    assert lock_root.get("devDependencies", {}) == pkg.get("devDependencies", {})
