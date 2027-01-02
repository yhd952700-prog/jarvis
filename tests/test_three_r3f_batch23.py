"""Batch 23 guard: three.js + React Three Fiber 3D division.

three 0.188.0 (MIT, Copyright (c) 2010-2026 three.js
authors) stays the sole shipped 3D engine authority
(frontend package-lock pin r188, lazy living-3d chunk,
render_value pinned revision / refuse_second_engine);
@react-three/fiber 8.18.0 (MIT, Copyright (c) 2019-2025
Poimandres) is a pinned React-renderer preset proven whole
in Actions POC via official @react-three/test-renderer
8.2.4 (CI-only), never a frontend dependency or second
scene authority. Entries three-check / r3f-check
status-only. Zero deletion honest, face not repaid.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_three_single_exit_entry_and_shipped_pin():
    src = _read("src/common/three_status.py")
    assert "'three', 'MIT', '0.188.0'" in src
    assert "subprocess" not in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"three-check": _run_three_check' in gw
    assert '"three-check": (' in gw
    pkg = json.loads(_read("frontend/package.json"))
    assert pkg["dependencies"]["three"] == "^0.188.0"
    lock = json.loads(_read("frontend/package-lock.json"))
    assert lock["packages"]["node_modules/three"][
        "version"] == "0.188.0"
    assert lock["packages"]["node_modules/react"][
        "version"] == "18.3.1"
    render = _read("src/common/render_value.py")
    assert 'THREE_PINNED_REVISION = "0.188.0"' in render
    assert "refuse_second_engine" in render
    assert (ROOT / "ui2-clean/assets/living-3d.js").exists()


def test_r3f_single_exit_entry_and_not_shipped():
    src = _read("src/common/r3f_status.py")
    assert "'@react-three/fiber', 'MIT', '8.18.0'" in src
    assert "subprocess" not in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"r3f-check": _run_r3f_check' in gw
    assert '"r3f-check": (' in gw
    pkg = json.loads(_read("frontend/package.json"))
    deps = {**pkg.get("dependencies", {}),
            **pkg.get("devDependencies", {})}
    assert "@react-three/fiber" not in deps
    assert "@react-three/test-renderer" not in deps
    lock = json.loads(_read("frontend/package-lock.json"))
    assert "node_modules/@react-three/fiber" not in lock["packages"]


def test_workflow_and_poc_pins():
    wf = _read(".github/workflows/tools-verify.yml")
    assert "threejs + r3f whole-official POC (batch 23)" in wf
    assert "scripts/three_r3f_poc.py" in wf
    poc = _read("scripts/three_r3f_poc.py")
    for pin in ('"three@0.188.0"', '"@react-three/fiber@8.18.0"',
                '"@react-three/test-renderer@8.2.4"',
                '"react@18.3.1"', '"react-dom@18.3.1"'):
        assert pin in poc, pin
    assert "sha512-GaivmqgAanchd5Jcw3qV2BY6HwWjkJsYDIuG7MHFNAi" in poc
    assert "sha512-FYZZqD0UUHUswKz3LQl2Z7H24AhD14XGTsIRw3SJaXU" in poc
    assert "THREE_R3F_POC" in poc
    assert "refuse_second_engine" in poc


def test_batch23_companion_records_and_batch24_seed():
    assert "batch 23" in _read("NOTICE.md")
    registry = _read("oss-registry.yaml")
    assert registry.count("SBOM winner batch 23 division") == 2
    assert "3D前端面分工" in _read(
        "docs/OSS-FACE-REPLACEMENT-20261231.md")
    assert "threejs/r3f 留1类分工" in _read(
        "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md")
    sbom_gen = _read("scripts/generate_sbom.py")
    assert '("@react-three/fiber", "8.18.0", "MIT"' in sbom_gen
    sbom = json.loads(_read("docs/compliance/sbom-cyclonedx.json"))
    by_name = {c["name"]: c for c in sbom["components"]}
    assert by_name["three"]["version"] == "0.188.0"
    assert by_name["@react-three/fiber"]["version"] == "8.18.0"
    assert by_name["@react-three/fiber"]["scope"] == "excluded"
    seed = _read("scripts/autonomous_scheduler.py")
    assert "batch 24: runtime/solver faces" in seed
    assert "deno + ortools whole official set" in seed
