"""Manifest check 2026-12-26: every manifest parses, refs resolve.

Scope: tracked manifest/package/pyproject/Cargo/composer/go.mod/
webmanifest files. JSON/TOML must parse; package.json needs name and
version; PWA webmanifests identical with icons on disk; visual-baseline
hashes match; LGPL materials exist with pinned size/sha256; plugin
entrypoint and composer autoload dirs exist. Build outputs (dist/),
payload binaries staged at packaging time, example-host TWA URLs and
the stamped release-lock snapshot (restamp is Hughes-only, drift
registered in docs/MANIFEST-CHECK-20261226.md) are out of scope.
"""
import hashlib
import json
import os
import re
import subprocess
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = re.compile(
    r"(^|/)(manifest[^/]*|[^/]*manifest[^/]*|package\.json|"
    r"pyproject\.toml|Cargo\.toml|composer\.json|go\.mod|"
    r".*\.webmanifest)$", re.I)


def _tracked():
    out = subprocess.check_output(
        ["git", "-C", ROOT, "ls-files"], text=True)
    return [f for f in out.splitlines() if PAT.search(f)]


def test_all_manifests_parse_and_packages_named():
    files = _tracked()
    assert len(files) >= 50
    for rel in files:
        path = os.path.join(ROOT, rel)
        if rel.endswith((".json", ".webmanifest")):
            data = json.load(open(path, encoding="utf-8"))
            if rel.endswith("package.json"):
                assert data.get("name"), rel
                assert data.get("version"), rel
        elif rel.endswith(".toml"):
            tomllib.load(open(path, "rb"))


def test_manifest_references_resolve():
    # PWA webmanifests: dual entry identical, icons on disk.
    blobs = []
    for rel in ("ui2-clean/manifest.webmanifest",
                "ui2-workbench/manifest.webmanifest"):
        path = os.path.join(ROOT, rel)
        blobs.append(open(path, "rb").read())
        for icon in json.load(open(path, encoding="utf-8"))["icons"]:
            dest = os.path.normpath(
                os.path.join(os.path.dirname(path), icon["src"]))
            assert os.path.isfile(dest), (rel, icon["src"])
    assert blobs[0] == blobs[1]
    # Visual baseline hashes.
    base = os.path.join(ROOT, "frontend/gates/visual-baseline")
    manifest = json.load(open(os.path.join(base, "manifest.json")))
    for name, sha in manifest["files"].items():
        data = open(os.path.join(base, name), "rb").read()
        assert hashlib.sha256(data).hexdigest() == sha, name
    # LGPL materials pinned size/sha256.
    base = os.path.join(ROOT, "packaging/lgpl-sources")
    manifest = json.load(open(os.path.join(base, "MANIFEST.json")))
    for item in manifest["materials"]:
        data = open(os.path.join(base, item["file"]), "rb").read()
        assert len(data) == item["size"], item["file"]
        assert hashlib.sha256(data).hexdigest() == item["sha256"]
    # Plugin entrypoint + composer autoload dirs.
    plugin = os.path.join(
        ROOT, "examples/external-plugins/readonly-greetings")
    entry = json.load(open(os.path.join(plugin, "manifest.json")))
    assert os.path.isfile(os.path.join(plugin, entry["entrypoint"]))
    sdk = os.path.join(ROOT, "sdk/php/jarvis-sdk")
    composer = json.load(open(os.path.join(sdk, "composer.json")))
    for section in ("autoload", "autoload-dev"):
        for mapping in composer.get(section, {}).values():
            dirs = mapping.values() if isinstance(mapping, dict) else [mapping]
            for rel in dirs:
                assert os.path.isdir(os.path.join(sdk, rel)), rel
    # Dual-engine node pin surfaces agree.
    dual = json.load(open(os.path.join(
        ROOT, "packaging/dual-engine-manifest.json")))
    pinned = dual["node"]["version"]
    for rel in (".nvmrc", "sidecar/.nvmrc"):
        assert open(os.path.join(ROOT, rel)).read().strip() == pinned
