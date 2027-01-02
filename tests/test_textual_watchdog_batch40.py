"""Batch 40 guard: textual + watchdog division.

textual 8.2.8 (MIT verbatim wheel LICENSE Copyright
(c) 2021 Will McGugan, wheel sha256 pinned) proven
whole in Actions POC (headless App pilot click,
count/label update) as preset only -- shipped
workbench sole UI authority, terminal_value sole
terminal judgement. watchdog 7.1.1 (Apache-2.0
verbatim wheel LICENSE Apache License Version 2.0
January 2004, wheel sha256 pinned) proven whole
(PollingObserver created+modified events, stop/join)
as preset only -- watch_value sole watchdog/monitor
judgement. Entries textual-check / watchdog-check
status-only. Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_textual_single_exit_entry_and_preset():
    src = _read("src/common/textual_status.py")
    assert "'8.2.8'" in src
    assert "MIT" in src
    assert "sole shipped UI" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"textual-check": _run_textual_check' in gw
    assert '"textual-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "textual_watchdog_poc" in wf
    assert "name: textual" in _read("oss-registry.yaml")
    poc = _read("scripts/textual_watchdog_poc.py")
    assert "wheel.read_bytes" not in poc  # streamed hash, never whole-wheel
    assert "267375fd402dc8d9" in poc
    assert "TEXTUAL_POC" in poc


def test_watchdog_single_exit_entry_and_preset():
    src = _read("src/common/watchdog_status.py")
    assert "'7.1.1'" in src
    assert "Apache-2.0" in src
    assert "sole watchdog/monitor" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"watchdog-check": _run_watchdog_check' in gw
    assert '"watchdog-check": (' in gw
    assert "name: watchdog" in _read("oss-registry.yaml")
    poc = _read("scripts/textual_watchdog_poc.py")
    assert "3bc20dfaf25567ff" in poc
    assert "WATCHDOG_POC" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/textual_status.py",
                "src/common/watchdog_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import textual" not in src
        assert "import watchdog" not in src


def test_batch41_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 41" in sched
    assert "xmltodict + stitch-skills" in sched
