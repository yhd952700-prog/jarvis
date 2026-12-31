"""Frontend vite configs must be typechecked, not just transpiled.

cluster10: the 15 frontend/vite.*.config.ts files are TypeScript, but
tsconfig.json includes only src/ and tsconfig.sw.json only the SW
entries, so `npm run typecheck` never checked a single build config.
Vite transpiles configs without typechecking, so a mistyped option
would stay silent until a build misbehaved. tsconfig.node.json now
covers the configs and the typecheck script runs it; @types/node is
declared (configs use __dirname/path/fs/crypto) instead of riding in
transitively through @types/papaparse.
"""

import fnmatch
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FE = ROOT / "frontend"


def _load(name):
    return json.loads((FE / name).read_text(encoding="utf-8"))


def _referenced_tsconfigs():
    script = _load("package.json")["scripts"]["typecheck"]
    refs = re.findall(r"-p\s+(\S+)", script)
    if re.search(r"(^|&&)\s*tsc\s+--noEmit(\s|&&|$)", script):
        refs.append("tsconfig.json")
    return refs


def test_every_tsconfig_is_run_by_typecheck():
    on_disk = {p.name for p in FE.glob("tsconfig*.json")}
    assert set(_referenced_tsconfigs()) == on_disk


def test_every_vite_config_is_in_a_typechecked_include():
    includes = []
    for name in _referenced_tsconfigs():
        includes += _load(name).get("include", [])
    configs = sorted(p.name for p in FE.glob("vite.*.config.ts"))
    assert configs, "no vite configs found"
    uncovered = [
        c for c in configs
        if not any(fnmatch.fnmatch(c, pat) for pat in includes)
    ]
    assert uncovered == []


def test_types_node_declared_at_locked_version():
    pkg = _load("package.json")
    lock = _load("package-lock.json")
    declared = pkg["devDependencies"]["@types/node"]
    locked = lock["packages"]["node_modules/@types/node"]["version"]
    assert declared.lstrip("^~") == locked
    assert lock["packages"][""]["devDependencies"] == pkg["devDependencies"]
