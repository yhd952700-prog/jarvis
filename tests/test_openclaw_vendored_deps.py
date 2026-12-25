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


def test_vendored_package_exports_and_runtime_imports_resolve():
    """Jarvis equivalent of upstream package-exports (residual B).

    Upstream normalization-core/package-exports.test.ts asserts the
    monorepo dist build layout and is registered not-applicable
    (vendor form is src-direct, no dist). The behaviour that
    matters here is the inverse: every workspace package.json
    exports/main/types target exists under src/ (never dist/), and
    every runtime (non type-only) relative import in the vendored
    cores resolves. This gate would have caught the missing
    agent-core harness/env/kill-tree.ts, which broke the
    @openclaw/agent-core "." entry while subpath smoke stayed
    green (fixed 2026-12-25, residual slice B).
    """
    import posixpath
    import re

    cores = TS_RUNTIME / "vendor/openclaw"
    problems = []
    for pkg in ("agent-core", "llm-core", "normalization-core", "ai"):
        root = cores / pkg
        manifest = json.loads(
            (root / "package.json").read_text(encoding="utf-8"))
        targets = []

        def walk(value, where, out):
            if isinstance(value, str):
                out.append((where, value))
            elif isinstance(value, dict):
                for key, item in value.items():
                    walk(item, f"{where}/{key}", out)

        walk(manifest.get("exports") or {}, "exports", targets)
        for key in ("main", "types"):
            if isinstance(manifest.get(key), str):
                targets.append((key, manifest[key]))
        assert targets, pkg
        for where, target in targets:
            if not target.startswith("./"):
                problems.append(f"{pkg} {where} not relative: {target}")
                continue
            if "/dist/" in target or target.startswith("./dist/"):
                problems.append(
                    f"{pkg} {where} points at dist (vendor form is "
                    f"src-direct): {target}")
            if not (root / target[2:]).is_file():
                problems.append(
                    f"{pkg} {where} target missing: {target}")

    # Runtime relative imports in vendored core sources (tests and
    # test-support excluded: the four registered not-applicable
    # suites import provider/gateway/session code deliberately not
    # vendored). Type-only imports are erasable and excluded --
    # e.g. ai/src/provider-options.ts type-imports the provider
    # layer; that type face stays a registered gap, not a runtime
    # break.
    statement = re.compile(
        r"(?:^|\n)\s*(import|export)\s+(type\s+)?[^;\"']*?"
        r"from\s*[\"'](\.[^\"']+)[\"']"
        r"|(?:^|\n)\s*import\s*[\"'](\.[^\"']+)[\"']"
        r"|import\s*\(\s*[\"'](\.[^\"']+)[\"']\s*\)",
        re.DOTALL)
    for path in sorted(cores.rglob("*.ts")):
        if ".test." in path.name or ".test-support." in path.name:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in statement.finditer(text):
            if match.group(2):  # import type / export type: erasable
                continue
            spec = match.group(3) or match.group(4) or match.group(5)
            rel = posixpath.normpath(posixpath.join(
                path.parent.relative_to(cores).as_posix(), spec))
            candidates = [rel, rel + ".ts", rel + "/index.ts"]
            if not any((cores / c).is_file() for c in candidates):
                problems.append(
                    f"unresolved runtime import {spec!r} in "
                    f"{path.relative_to(cores).as_posix()}")
    assert problems == []
