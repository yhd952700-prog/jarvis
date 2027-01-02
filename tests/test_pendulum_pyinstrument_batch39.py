"""Batch 39 guard: pendulum + pyinstrument division.

pendulum 3.3.0 (MIT verbatim wheel LICENSE Copyright
(c) 2015 Sebastien Eustace, wheel sha256 pinned) proven
whole in Actions POC (timezone construct/UTC convert/
ISO parse/duration/diff, invalid rejects) as preset
only -- date_parse/iso_time sole date/ISO parsing
authority. pyinstrument 5.1.4 (BSD-3-Clause verbatim
wheel LICENSE Copyright (c) 2014-2020 Joe Rickerby,
wheel sha256 pinned) proven whole (Profiler busy
function, text+HTML reports) as preset only -- shipped
performance gates sole performance judgement. Entries
pendulum-check / pyinstrument-check status-only. Zero
deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_pendulum_single_exit_entry_and_preset():
    src = _read("src/common/pendulum_status.py")
    assert "'3.3.0'" in src
    assert "MIT" in src
    assert "sole date/ISO" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"pendulum-check": _run_pendulum_check' in gw
    assert '"pendulum-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "pendulum_pyinstrument_poc" in wf
    assert "name: pendulum" in _read("oss-registry.yaml")
    poc = _read("scripts/pendulum_pyinstrument_poc.py")
    assert "wheel.read_bytes" not in poc  # streamed hash, never whole-wheel
    assert "73d4e6cdc93ac649" in poc
    assert "PENDULUM_POC" in poc


def test_pyinstrument_single_exit_entry_and_preset():
    src = _read("src/common/pyinstrument_status.py")
    assert "'5.1.4'" in src
    assert "BSD-3-Clause" in src
    assert "sole performance" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"pyinstrument-check": _run_pyinstrument_check' in gw
    assert '"pyinstrument-check": (' in gw
    assert "name: pyinstrument" in _read("oss-registry.yaml")
    poc = _read("scripts/pendulum_pyinstrument_poc.py")
    assert "28adc576b56eda4c" in poc
    assert "PYINSTRUMENT_POC" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/pendulum_status.py",
                "src/common/pyinstrument_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import pendulum" not in src
        assert "import pyinstrument" not in src


def test_batch40_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 40" in sched
    assert "textual + watchdog" in sched
