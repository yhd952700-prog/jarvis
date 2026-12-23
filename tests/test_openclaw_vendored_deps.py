"""OpenClaw vendor slice A: typebox/libphonenumber-js vendored sources.

Pins: manifest registration exact, SBOM components registered,
payload gate tree hashes green on the real tree and red on drift /
bare specifier / node_modules, cores carry no bare specifiers, and
the sidecar zero-dependency contract is untouched.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TS_RUNTIME = ROOT / "src/integrations/openclaw/ts_runtime"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_manifest_and_sbom_registration():
    manifest = json.loads(
        (ROOT / "packaging/dual-engine-manifest.json").read_text(
            encoding="utf-8"))
    vendored = manifest["vendored_dependencies"]
    assert [(d["name"], d["version"], d["license"]) for d in vendored] == [
        ("typebox", "1.4.5", "MIT"),
        ("libphonenumber-js", "1.13.17", "MIT"),
    ]
    for dep in vendored:
        assert (ROOT / dep["path"]).is_dir()
        assert (ROOT / dep["license_file"]).is_file()
        assert dep["integrity"].startswith("sha512-")
    sbom = json.loads(
        (ROOT / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    by_name = {c["name"]: c for c in sbom["components"]}
    for dep in vendored:
        comp = by_name[dep["name"]]
        assert comp["version"] == dep["version"]
        assert comp["license"] == "MIT"
        assert comp["type"] == "vendored_dependency"
        assert comp["sbom_action"] == "append"
    root_sbom = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    root_names = {c["name"] for c in root_sbom["components"]}
    assert {"typebox", "libphonenumber-js"} <= root_names
    for rel in ("packaging/third-party-notices.template.txt",
                "docs/compliance/THIRD-PARTY-NOTICES.txt"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "typebox 1.4.5" in text, rel
        assert "libphonenumber-js 1.13.17" in text, rel


def test_no_bare_specifiers_and_no_npm_dependencies():
    import re

    bare = re.compile(r"""["'](?:typebox|libphonenumber-js)(?:/[^"']*)?["']""")
    cores = TS_RUNTIME / "vendor/openclaw"
    offenders = [
        str(p.relative_to(ROOT))
        for p in cores.rglob("*.ts")
        if bare.search(p.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert offenders == []
    for rel in ("package.json",
                "vendor/openclaw/agent-core/package.json",
                "vendor/openclaw/llm-core/package.json",
                "vendor/openclaw/normalization-core/package.json"):
        package = json.loads((TS_RUNTIME / rel).read_text(encoding="utf-8"))
        deps = package.get("dependencies") or {}
        assert "typebox" not in deps and "libphonenumber-js" not in deps, rel
    sidecar = json.loads(
        (ROOT / "sidecar/package.json").read_text(encoding="utf-8"))
    assert not sidecar.get("dependencies")


def test_payload_gate_green_and_red_on_drift(tmp_path):
    gate = _load("pack_dual_engine_payload_vendor",
                 "packaging/dual_engine_payload.py")
    assert gate.vendored_deps_problems(ROOT) == []

    fake = tmp_path / "repo"
    target = (fake / "src/integrations/openclaw/ts_runtime/vendor/deps")
    shutil.copytree(TS_RUNTIME / "vendor/deps", target)
    cores = fake / "src/integrations/openclaw/ts_runtime/vendor/openclaw"
    cores.mkdir(parents=True)
    assert gate.vendored_deps_problems(fake) == []

    drift = target / "typebox/build/index.mjs"
    drift.write_text(drift.read_text(encoding="utf-8") + "\n// drift\n",
                     encoding="utf-8")
    problems = gate.vendored_deps_problems(fake)
    assert any("typebox" in p and "drift" in p for p in problems), problems

    nm = target / "libphonenumber-js/node_modules/evil/index.js"
    nm.parent.mkdir(parents=True)
    nm.write_text("export {}\n", encoding="utf-8")
    problems = gate.vendored_deps_problems(fake)
    assert any("node_modules" in p for p in problems), problems

    (cores / "evil.ts").write_text(
        'import { Type } from "typebox";\n', encoding="utf-8")
    problems = gate.vendored_deps_problems(fake)
    assert any("bare" in p for p in problems), problems
