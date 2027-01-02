"""Batch 16 guard: esbuild + rolldown bundler division.

vite (^5.4.10, every frontend build:* script) stays the
frontend build authority.  esbuild 0.28.2 (MIT, npm tarball
LICENSE.md verbatim, Copyright (c) 2020 Evan Wallace) is
the pinned devDependency minifier under vite (vite configs
set minify: "esbuild").  rolldown 1.6.0 (MIT, npm tarball
LICENSE verbatim, Copyright (c) 2024-present VoidZero Inc.
& Contributors) is proven whole in the Actions POC but
does not become a second bundler authority this batch: no
rolldown devDependency or config.  Both exits stay
status-only behind approval (entries esbuild-check /
rolldown-check).  Zero deletion honest.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _deps():
    pkg = json.loads((ROOT / "frontend/package.json").read_text(
        encoding="utf-8"))
    return pkg, {**pkg.get("dependencies", {}),
                 **pkg.get("devDependencies", {})}


def test_esbuild_single_exit_entry_and_vite_minifier():
    src = (ROOT / "src/common/esbuild_status.py").read_text(
        encoding="utf-8")
    assert "cli_tool_status('esbuild', 'MIT', '0.28.2'" in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"esbuild-check": _run_esbuild_check' in gw
    pkg, deps = _deps()
    assert deps["esbuild"] == "0.28.2"
    assert deps["vite"] == "^5.4.10"
    builds = [v for k, v in pkg["scripts"].items()
              if k.startswith("build")]
    assert builds and all("vite build" in v or "node " in v
                          for v in builds)
    configs = list((ROOT / "frontend").glob("vite*.config.ts"))
    assert configs
    assert any('minify: "esbuild"' in c.read_text(
        encoding="utf-8") for c in configs)


def test_rolldown_single_exit_entry_no_second_authority():
    src = (ROOT / "src/common/rolldown_status.py").read_text(
        encoding="utf-8")
    assert "cli_tool_status('rolldown', 'MIT', '1.6.0'" in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"rolldown-check": _run_rolldown_check' in gw
    _, deps = _deps()
    assert "rolldown" not in deps
    assert not list((ROOT / "frontend").glob("rolldown*"))
    assert not list(ROOT.glob("rolldown*"))


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/frontend_bundler_poc.py").read_text(
        encoding="utf-8")
    assert "esbuild_status" in poc
    assert "rolldown_status" in poc
    assert "esbuild@0.28.2" in poc
    assert "rolldown@1.6.0" in poc
    assert "--bundle" in poc
    assert "--loader=ts" in poc
    assert "Could not resolve" in poc
    assert "Evan Wallace" in poc
    assert "VoidZero" in poc
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "frontend_bundler_poc.py" in wf
    assert "test_frontend_bundler_batch16.py" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "esbuild" in class1
    assert "rolldown" in class1
    assert "批次16" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "2020 Evan Wallace" in notice
    assert "VoidZero" in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert "batch 16" in registry
