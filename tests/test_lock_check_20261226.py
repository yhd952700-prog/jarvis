"""Lock check 2026-12-26: tracked lockfiles parse and match manifests.

Scope: git-tracked uv.lock + package-lock.json files. Each lock must
parse, name/version must match its sibling manifest, root
dependencies/devDependencies/workspaces in the lock must equal the
manifest's, registry entries must carry version+integrity (workspace
links exempt), and uv.lock's root package must match pyproject.
Classified no-lock surfaces: sidecar (zero third-party deps), Go
modules (zero require), eap click-through (lock gitignored by its own
.gitignore), Rust SDK library (Cargo.lock covered by the blanket
*.lock ignore, library convention). External registries are not
probed; drift is registered in docs/LOCK-CHECK-20261226.md.
"""
import json
import os
import re
import subprocess
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCKS = ("uv.lock", "package-lock.json")


def _tracked_locks():
    out = subprocess.check_output(
        ["git", "-C", ROOT, "ls-files"], text=True)
    return [f for f in out.splitlines()
            if os.path.basename(f) in LOCKS]


def _dep_names(deps):
    names = set()
    for dep in deps:
        match = re.match(r"^([A-Za-z0-9_.-]+)", dep)
        names.add(re.sub(r"[-_.]+", "-", match.group(1).lower()))
    return names


def test_package_locks_match_manifests():
    locks = [f for f in _tracked_locks()
             if f.endswith("package-lock.json")]
    assert len(locks) >= 4
    for rel in locks:
        lock = json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
        manifest_rel = os.path.join(os.path.dirname(rel), "package.json")
        manifest = json.load(
            open(os.path.join(ROOT, manifest_rel), encoding="utf-8"))
        assert lock["lockfileVersion"] == 3, rel
        assert lock["name"] == manifest["name"], rel
        assert lock["version"] == manifest["version"], rel
        root_entry = lock["packages"][""]
        for section in ("dependencies", "devDependencies", "workspaces"):
            assert root_entry.get(section, {} if section != "workspaces"
                                  else []) == manifest.get(
                section, {} if section != "workspaces" else []), (
                rel, section)
        for path, entry in lock["packages"].items():
            if not path or entry.get("link"):
                continue
            assert entry.get("version"), (rel, path)
            if str(entry.get("resolved", "")).startswith("http"):
                assert entry.get("integrity"), (rel, path)


def test_uv_lock_matches_pyproject():
    assert "uv.lock" in _tracked_locks()
    lock = tomllib.load(open(os.path.join(ROOT, "uv.lock"), "rb"))
    project = tomllib.load(
        open(os.path.join(ROOT, "pyproject.toml"), "rb"))["project"]
    packages = {pkg["name"]: pkg for pkg in lock["package"]}
    # uv forked resolution legitimately pins one name at two
    # versions (typer marker split); exact name+version dup is drift.
    seen = [(pkg["name"], pkg["version"]) for pkg in lock["package"]]
    assert len(set(seen)) == len(seen)
    root_pkg = packages[project["name"]]
    assert root_pkg["version"] == project["version"]
    assert root_pkg["source"] == {"editable": "."}
    assert _dep_names(project["dependencies"]) == {
        dep["name"] for dep in root_pkg["dependencies"]}
    for extra_deps in project.get("optional-dependencies", {}).values():
        assert _dep_names(extra_deps) <= set(packages)
    for pkg in lock["package"]:
        if pkg.get("source", {}).get("registry"):
            assert pkg.get("sdist") or pkg.get("wheels"), pkg["name"]


def test_no_lock_surfaces_are_dependency_free():
    sidecar = json.load(open(
        os.path.join(ROOT, "sidecar/package.json"), encoding="utf-8"))
    assert not sidecar.get("dependencies")
    assert not sidecar.get("devDependencies")
    for rel in ("go-engine/go.mod", "sdk/go/jarvis/go.mod"):
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        assert "require" not in text, rel
