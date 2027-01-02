"""Batch 15 guard: biome + oxc frontend lint division.

@biomejs/biome 2.6.12 (MIT OR Apache-2.0, npm tarball
LICENSE-MIT verbatim, Copyright (c) 2023 Biome Developers
and Contributors) is the frontend lint/format authority:
pinned devDependency, frontend/biome.json single config,
lint:biome script.  oxlint 1.100.0 (MIT, npm tarball
LICENSE verbatim, Copyright (c) 2024-present VoidZero Inc.
& Contributors, Copyright (c) 2023 Boshen) is proven whole
in the Actions POC but does not become a second repo gate
this batch.  Both exits stay status-only behind approval
(entries biome-check / oxc-check).  Zero deletion honest.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_biome_single_exit_entry_and_config():
    src = (ROOT / "src/common/biome_status.py").read_text(
        encoding="utf-8")
    assert "path_tool_status('biome', 'MIT OR Apache-2.0'" in src
    assert "pinned_version='2.6.12'" in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"biome-check": _run_biome_check' in gw
    pkg = json.loads((ROOT / "frontend/package.json").read_text(
        encoding="utf-8"))
    assert pkg["devDependencies"]["@biomejs/biome"] == "2.6.12"
    assert pkg["scripts"]["lint:biome"] == "biome check src"
    assert (ROOT / "frontend/biome.json").is_file()


def test_oxc_single_exit_entry_no_second_gate():
    src = (ROOT / "src/common/oxc_status.py").read_text(
        encoding="utf-8")
    assert "cli_tool_status('oxc', 'MIT', '1.100.0'" in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"oxc-check": _run_oxc_check' in gw
    pkg = json.loads((ROOT / "frontend/package.json").read_text(
        encoding="utf-8"))
    deps = {**pkg.get("dependencies", {}),
            **pkg.get("devDependencies", {})}
    assert "oxlint" not in deps


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/frontend_lint_poc.py").read_text(
        encoding="utf-8")
    assert "biome_status" in poc
    assert "oxc_status" in poc
    assert "@biomejs/biome@2.6.12" in poc
    assert "oxlint@1.100.0" in poc
    assert '"check"' in poc
    assert "--stdin-file-path=snippet.ts" in poc
    assert "no-debugger" in poc
    assert "Biome Developers" in poc
    assert "VoidZero" in poc
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "frontend_lint_poc.py" in wf
    assert "test_frontend_lint_batch15.py" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "biome" in class1
    assert "oxc" in class1
    assert "批次15" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "2023 Biome Developers" in notice
    assert "VoidZero" in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert "batch 15" in registry
