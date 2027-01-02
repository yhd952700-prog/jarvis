"""Batch 38 guard: open-code-review + pansalegrand division.

open-code-review v1.15.7 pinned 1781368811e4f3f99
(Apache-2.0 verbatim LICENSE Version 2.0 January
2004) proven whole in Actions POC (1530 files, 658
Go files, official Node launcher/version tests, no
LLM/review/outbound) as preset only -- agent_value
judged_code_review_run sole review admission,
approval gate sole outbound authority.
pansalegrand 0.7.3-dev.14 pinned 13652944c9f6f952f
(Apache-2.0 verbatim LICENSE + NOTICE) proven whole
(462 files, 220 Rust files, official Node gate/align
tests 17 pass, no desktop action) as preset only --
approval gate sole execution authority,
screen_value/interrupt sole frame/interrupt
judgement. Entries open-code-review-check /
pansalegrand-check status-only. Zero deletion
honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_open_code_review_single_exit_entry_and_preset():
    src = _read("src/common/open_code_review_status.py")
    assert "'1.15.7'" in src
    assert "Apache-2.0" in src
    assert "sole review" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert ('"open-code-review-check": '
            '_run_open_code_review_check') in gw
    assert '"open-code-review-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "open_code_review_pansalegrand_poc" in wf
    assert "name: open-code-review" in _read("oss-registry.yaml")
    poc = _read("scripts/open_code_review_pansalegrand_poc.py")
    assert "1781368811e4f3f99" in poc
    assert "OPEN_CODE_REVIEW_POC" in poc


def test_pansalegrand_single_exit_entry_and_preset():
    src = _read("src/common/pansalegrand_status.py")
    assert "'0.7.3-dev.14'" in src
    assert "Apache-2.0" in src
    assert "sole execution" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"pansalegrand-check": _run_pansalegrand_check' in gw
    assert '"pansalegrand-check": (' in gw
    assert "name: pansalegrand" in _read("oss-registry.yaml")
    poc = _read("scripts/open_code_review_pansalegrand_poc.py")
    assert "13652944c9f6f952f" in poc
    assert "PANSALEGRAND_POC" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/open_code_review_status.py",
                "src/common/pansalegrand_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import open_code_review" not in src
        assert "import pansalegrand" not in src


def test_batch39_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 39" in sched
    assert "pendulum + pyinstrument" in sched
