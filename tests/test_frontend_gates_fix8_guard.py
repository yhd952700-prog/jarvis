"""frontend-gates-fix8: declared node floor must cover locked deps.

frontend/package.json declared engines.node >=18.0.0, but the direct
runtime dependency pdfjs-dist 6.5.438 requires node >=22.13.0 || >=24
(and transitive saxen >=20.12) -- anyone trusting the declared floor on
node 18/20 gets EBADENGINE / a broken install, while the project itself
pins node 24.24.0 (.nvmrc + workflows). The declared floor must be at
least the highest minimum node version among non-optional locked
packages, and the lock root must mirror package.json engines.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_RE = re.compile(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?")


def _version(text):
    match = VERSION_RE.search(text)
    return tuple(int(part or 0) for part in match.groups()) if match else (0, 0, 0)


def _spec_floor(spec):
    # Lowest node version satisfying any || alternative of an engines spec.
    return min(_version(alt) for alt in spec.split("||"))


def test_frontend_node_floor_covers_locked_deps():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    declared = _spec_floor(pkg["engines"]["node"])
    offenders = {}
    for path, meta in lock["packages"].items():
        if not path or meta.get("optional"):
            continue
        spec = (meta.get("engines") or {}).get("node")
        if spec and _spec_floor(spec) > declared:
            offenders[path] = spec
    assert offenders == {}, (
        f"declared node floor {declared} below locked deps: {offenders}"
    )


def test_frontend_lock_root_engines_mirror_package_json():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    assert lock["packages"][""].get("engines") == pkg.get("engines")
