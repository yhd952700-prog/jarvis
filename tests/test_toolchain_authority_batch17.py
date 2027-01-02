"""Batch 17 guard: vite + uv toolchain authority division.

vite 5.4.21 (MIT, npm tarball LICENSE.md verbatim,
Copyright (c) 2019-present, VoidZero Inc. and Vite
contributors) is the frontend build authority (every
frontend build:* script, package-lock pin); rolldown stays
proven-not-switched (batch 16), no second bundler.  uv
0.14.0 (MIT OR Apache-2.0, wheel LICENSE-MIT verbatim
Copyright (c) 2025-2026 Astral Software Inc. plus
LICENSE-APACHE; old Apache-2.0-only registration corrected)
is the Python package/project authority for the lock
surface; pip stays the hash-pinned CI installer, not a
second resolver.  Both exits stay status-only behind
approval (entries vite-check / uv-check).  Zero deletion
honest.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_vite_single_exit_entry_and_build_authority():
    src = (ROOT / "src/common/vite_status.py").read_text(
        encoding="utf-8")
    assert "cli_tool_status('vite', 'MIT', '5.4.21'" in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"vite-check": _run_vite_check' in gw
    pkg = json.loads((ROOT / "frontend/package.json")
                     .read_text(encoding="utf-8"))
    assert pkg["devDependencies"]["vite"] == "^5.4.10"
    lock = json.loads((ROOT / "frontend/package-lock.json")
                      .read_text(encoding="utf-8"))
    assert lock["packages"]["node_modules/vite"][
        "version"] == "5.4.21"
    builds = [v for k, v in pkg["scripts"].items()
              if k.startswith("build")]
    assert builds and all("vite build" in v or "node " in v
                          for v in builds)
    deps = {**pkg.get("dependencies", {}),
            **pkg.get("devDependencies", {})}
    assert "rolldown" not in deps


def test_uv_single_exit_entry_licence_corrected():
    src = (ROOT / "src/common/uv_status.py").read_text(
        encoding="utf-8")
    assert ("cli_tool_status('uv', 'MIT OR Apache-2.0', "
            "'0.14.0'") in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"uv-check": _run_uv_check' in gw
    assert (ROOT / "uv.lock").is_file()
    ci_req = (ROOT / "packaging/ci-tools-verify-"
              "requirements.txt").read_text(encoding="utf-8")
    assert "uv==0.14.0" in ci_req


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/toolchain_authority_poc.py"
           ).read_text(encoding="utf-8")
    assert "vite_status" in poc
    assert "uv_status" in poc
    assert "vite@5.4.21" in poc
    assert "uv==0.14.0" in poc
    assert '"build"' in poc
    assert '"init"' in poc
    assert '"lock"' in poc
    assert '"sync"' in poc
    assert '"compile"' in poc
    assert "VoidZero" in poc
    assert "Astral" in poc
    wf = (ROOT / ".github/workflows/tools-verify.yml"
          ).read_text(encoding="utf-8")
    assert "toolchain_authority_poc.py" in wf
    assert "test_toolchain_authority_batch17.py" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "vite" in class1
    assert "uv" in class1
    assert "批次17" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "VoidZero Inc. and Vite" in notice
    assert "MIT OR Apache-2.0" in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert "batch 17" in registry
    assert "- name: vite" in registry
