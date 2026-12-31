"""Dep check 2026-12-26: dependency declarations have no duplicates.

Scope: pyproject core + optional-dependencies (no duplicate normalized
name inside one scope, every core dep carries a version specifier, no
URL/VCS deps, every declared name present in uv.lock) and tracked
package.json files (dependencies and devDependencies disjoint, no
*/latest ranges). Cross-scope repeats (core vs extra) are classified
in docs/DEP-CHECK-20261226.md, not banned: extras may tighten a core
floor. External registries are not probed; nothing is upgraded here.
"""
import json
import os
import re
import subprocess
import tomllib
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def _req_name(dep):
    return _norm(re.match(r"\s*([A-Za-z0-9_.-]+)", dep).group(1))


def _project():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as fh:
        return tomllib.load(fh)["project"]


def test_pyproject_no_duplicate_declarations():
    project = _project()
    scopes = [("core", project["dependencies"])]
    scopes += [(f"extra:{k}", v) for k, v in
               project.get("optional-dependencies", {}).items()]
    for scope, deps in scopes:
        counts = Counter(_req_name(d) for d in deps)
        dups = sorted(k for k, c in counts.items() if c > 1)
        assert not dups, (scope, dups)


def test_pyproject_core_specifiers_and_lock_presence():
    project = _project()
    for dep in project["dependencies"]:
        assert re.search(r"[<>=!~]", dep.split(";")[0]), dep
        assert "://" not in dep and "git+" not in dep, dep
    with open(os.path.join(ROOT, "uv.lock"), "rb") as fh:
        locked = {_norm(p["name"]) for p in tomllib.load(fh)["package"]}
    declared = {_req_name(d) for d in project["dependencies"]}
    for deps in project.get("optional-dependencies", {}).values():
        declared |= {_req_name(d) for d in deps}
    assert declared <= locked, sorted(declared - locked)


def test_package_json_no_overlap_or_open_ranges():
    out = subprocess.check_output(
        ["git", "-C", ROOT, "ls-files"], text=True)
    manifests = [f for f in out.splitlines()
                 if os.path.basename(f) == "package.json"]
    assert len(manifests) >= 8
    for rel in manifests:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            data = json.load(fh)
        deps = data.get("dependencies") or {}
        dev = data.get("devDependencies") or {}
        assert not (set(deps) & set(dev)), (rel, sorted(set(deps) & set(dev)))
        for name, spec in {**deps, **dev}.items():
            assert str(spec).strip() not in ("*", "latest", ""), (rel, name)
