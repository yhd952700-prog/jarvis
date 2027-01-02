"""ci-npm manifest companions guard (merge-gate CI 53307939206).

20d5e9cf added packaging/ci-npm-{feishu-cli,pi,tauri-cli} locked
npm manifests (zizmor adhoc-packages) without the same-diff
NOTICE.md + SBOM + LICENSE-INVENTORY companions the merge gate
demands for any package.json change. Root cause: neither
generator read the ci-npm manifests, so a companion regen was a
zero diff. generate_sbom now reads every manifest+lock (exact
pin, lock version/license/integrity) and stamps lock provenance
onto the registered SBOM components; license_inventory emits and
drift-checks the ci_npm_manifests section. This guard pins
manifests, SBOM, inventory and NOTICE together so a manifest
change without companion regen goes red here, not in CI.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

EXPECTED = {
    "@larksuite/cli": ("1.0.102", "MIT", 7),
    "@earendil-works/pi-coding-agent": ("1.11.0", "MIT", 121),
    "@tauri-apps/cli": ("2.13.1", "Apache-2.0 OR MIT", 12),
}


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_ci_npm_manifests_read_with_lock_truth():
    deps = _load("generate_sbom").ci_npm_direct_deps(ROOT)
    assert {d["name"]: (d["version"], d["license"],
                         d["locked_packages"]) for d in deps} == EXPECTED
    for dep in deps:
        assert (ROOT / dep["manifest"]).exists()
        assert (ROOT / dep["lock"]).exists()


def test_sbom_components_carry_ci_npm_provenance():
    generator = _load("generate_sbom")
    sbom = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    by_purl = {c.get("purl"): c for c in sbom["components"]}
    for dep in generator.ci_npm_direct_deps(ROOT):
        component = by_purl[dep["purl"]]
        assert component["version"] == dep["version"]
        assert component["scope"] == "excluded"
        properties = {p["name"]: p["value"]
                      for p in component["properties"]}
        assert properties["liuhao:ci-npm-manifest"] == dep["lock"]
        assert properties["liuhao:ci-npm-locked-packages"] == str(
            dep["locked_packages"])


def test_inventory_and_notice_carry_ci_npm_companions():
    inventory = _load("license_inventory")
    committed = json.loads(
        (ROOT / "compliance/LICENSE-INVENTORY.json").read_text(
            encoding="utf-8"))
    assert committed["ci_npm_manifests"] == inventory.ci_npm_manifests()
    assert committed["count"] == len(committed["items"])
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    for dep in inventory.ci_npm_manifests():
        assert dep["manifest"] in notice
        assert dep["name"] in notice
        assert dep["version"] in notice


def _write_manifest(root, name, pin, lock_version, license_id="MIT",
                    integrity="sha512-AAAA"):
    manifest_dir = root / "packaging" / "ci-npm-demo"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "package.json").write_text(json.dumps({
        "name": "ci-npm-demo", "private": True,
        "dependencies": {name: pin}}), encoding="utf-8")
    (manifest_dir / "package-lock.json").write_text(json.dumps({
        "lockfileVersion": 3,
        "packages": {
            "": {"dependencies": {name: pin}},
            f"node_modules/{name}": {
                "version": lock_version, "license": license_id,
                "integrity": integrity},
        }}), encoding="utf-8")
    return manifest_dir


def test_unregistered_or_drifted_ci_npm_dep_fails_loudly(tmp_path):
    generator = _load("generate_sbom")
    _write_manifest(tmp_path, "@demo/tool", "1.0.0", "1.0.0")
    deps = generator.ci_npm_direct_deps(tmp_path)
    assert [d["purl"] for d in deps] == ["pkg:npm/%40demo/tool@1.0.0"]
    sbom = tmp_path / "sbom.json"
    sbom.write_text(json.dumps({"components": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="no SBOM component"):
        generator.append_ci_npm_provenance(sbom, root=tmp_path)

    drift = tmp_path / "drift"
    _write_manifest(drift, "@demo/tool", "1.0.0", "2.0.0")
    with pytest.raises(ValueError, match="lock version"):
        generator.ci_npm_direct_deps(drift)

    floating = tmp_path / "floating"
    _write_manifest(floating, "@demo/tool", "^1.0.0", "1.0.0")
    with pytest.raises(ValueError, match="not exact"):
        generator.ci_npm_direct_deps(floating)
