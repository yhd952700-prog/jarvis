"""ScanCode 源码级许可证门守卫（2026-12-25 开源队列复核 A 片）。

合成报告真咬合：AGPL/SSPL/BUSL 硬挡、GPL 只报、宽松放行、豁免须带
理由、工具未装/版本不符/报告结构不对一律 exit 2 不假装干净。
真实 ScanCode 二进制不在 CI 必装面（外部钉版工具，仿 gitleaks），
本测试只用合成 JSON + 假二进制走全判定链。
"""

from __future__ import annotations

import importlib.util
import json
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "scancode_gate.py"


def _load():
    spec = importlib.util.spec_from_file_location("scancode_gate", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = _load()


def _report(tmp_path: Path, files: list[dict]) -> Path:
    path = tmp_path / "scan.json"
    path.write_text(json.dumps({"files": files, "errors": []}), encoding="utf-8")
    return path


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], check=False, capture_output=True, text=True
    )


def test_classify_levels():
    assert gate.classify_expression("agpl-3.0-only") == "block"
    assert gate.classify_expression("sspl-1.0") == "block"
    assert gate.classify_expression("busl-1.1") == "block"
    assert gate.classify_expression("cc-by-nc-4.0") == "block"
    assert gate.classify_expression("gpl-3.0-only") == "warn"
    assert gate.classify_expression("lgpl-2.1-or-later") == "warn"
    assert gate.classify_expression("apache-2.0") == "ok"
    assert gate.classify_expression("mit") == "ok"
    # OR 宽松支不自动放行：选支须走豁免清单写理由
    assert gate.classify_expression("apache-2.0 OR gpl-2.0-only") == "warn"


def test_agpl_blocks_and_report_only(tmp_path):
    report = _report(
        tmp_path,
        [
            {"path": "a.py", "type": "file",
             "detected_license_expression": "agpl-3.0-only"},
            {"path": "b.py", "type": "file",
             "detected_license_expression": "mit"},
        ],
    )
    proc = _run("--from-json", str(report))
    assert proc.returncode == 1
    assert "BLOCK a.py" in proc.stdout
    proc = _run("--from-json", str(report), "--report-only")
    assert proc.returncode == 0
    assert "BLOCK a.py" in proc.stdout


def test_gpl_warns_not_blocks(tmp_path):
    report = _report(
        tmp_path,
        [{"path": "c.c", "type": "file",
          "license_detections": [{"license_expression": "gpl-2.0-only"}]}],
    )
    proc = _run("--from-json", str(report))
    assert proc.returncode == 0
    assert "WARN c.c" in proc.stdout


def test_allowlist_requires_reason_and_exempts(tmp_path):
    report = _report(
        tmp_path,
        [{"path": "vendored/x.py", "type": "file",
          "detected_license_expression": "agpl-3.0-only"}],
    )
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps([{"path": "vendored/x.py",
                                 "license": "agpl-3.0-only"}]), encoding="utf-8")
    assert _run("--from-json", str(report), "--allowlist", str(bad)).returncode == 2
    good = tmp_path / "good.json"
    good.write_text(
        json.dumps([{"path": "vendored/x.py", "license": "agpl-3.0-only",
                     "reason": "test fixture only, never shipped"}]),
        encoding="utf-8",
    )
    proc = _run("--from-json", str(report), "--allowlist", str(good))
    assert proc.returncode == 0
    assert "EXEMPT vendored/x.py" in proc.stdout


def test_malformed_report_is_error_not_clean(tmp_path):
    path = tmp_path / "scan.json"
    path.write_text(json.dumps({"nope": []}), encoding="utf-8")
    assert _run("--from-json", str(path)).returncode == 2


def test_missing_tool_is_error_not_clean(tmp_path):
    proc = _run("--scancode", str(tmp_path / "no-such-scancode"), str(tmp_path))
    assert proc.returncode == 2


def test_version_mismatch_is_error(tmp_path):
    fake = tmp_path / "scancode"
    fake.write_text("#!/bin/sh\necho 'ScanCode version 0.0.1'\n", encoding="utf-8")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    proc = _run("--scancode", str(fake), str(tmp_path))
    assert proc.returncode == 2
    assert "pinned" in proc.stderr


def test_pin_registered_in_oss_registry():
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "name: scancode-toolkit" in registry
    assert f"version: {gate.SCANCODE_PIN}" in registry
