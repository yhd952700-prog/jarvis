"""E28 省人工度量：分类/MTTR/畸形行/缺失日志。"""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _module():
    spec = importlib.util.spec_from_file_location(
        "recovery_savings_report", ROOT / "scripts" / "recovery_savings_report.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LOG = """2026-12-11T10:00:00Z INFO supervisor gw: death report written: /tmp/x.json
2026-12-11T10:00:30Z WARNING supervisor gw: child exit code 3; restarting in 0.20s
2026-12-11T11:00:00Z INFO checkpoint resume from /tmp/ckpt.json
2026-12-11T12:00:00Z INFO watchdog recovered gateway
普通一行没有事件

2026-12-11T13:00:00Z ERROR supervisor gw: giving up, dead-lettered
"""


def test_counts_mttr_and_line_refs(tmp_path):
    mod = _module()
    log = tmp_path / "supervisor.log"
    log.write_text(LOG, encoding="utf-8")
    report = mod.analyze([log])
    assert report["counts"]["death"] == 2
    assert report["counts"]["self_heal_restart"] == 1
    assert report["counts"]["checkpoint_resume"] == 1
    assert report["counts"]["watchdog_recovery"] == 1
    assert report["automated_recoveries"] == 3
    assert report["unrecovered_deaths"] == 1
    assert report["mttr_samples"] == 1
    assert report["mttr_seconds_avg"] == 30.0
    assert report["malformed_lines"] == 1
    markdown = mod.render_markdown(report)
    assert f"{log}:1" in markdown and f"{log}:2" in markdown


def test_malformed_bytes_and_missing_file(tmp_path, capsys):
    mod = _module()
    log = tmp_path / "bad.log"
    log.write_bytes(b"\xff\xfe broken\nsupervisor gw: restarting now\n")
    report = mod.analyze([log])
    assert report["malformed_lines"] >= 1
    assert report["counts"]["self_heal_restart"] == 1
    assert mod.main([str(tmp_path / "nope.log")]) == 2
    assert "缺失" in capsys.readouterr().err
