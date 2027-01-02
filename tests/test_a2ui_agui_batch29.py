"""Batch 29 guard: a2ui + ag-ui division.

a2ui-core 0.10.0 (Apache-2.0, wheel source headers
Copyright 2024 Google LLC) proven whole in Actions POC
(BasicCatalog v1.0, surface lifecycle, INTEGRITY_ERROR)
as agent-ui preset only -- locked workbench stays sole
shipped UI authority. ag-ui-protocol 1.0.1 (MIT, wheel
LICENSE Copyright (c) 2025 Tawkit Inc. / Markus Ecker)
proven whole (typed events, EventEncoder SSE,
ValidationError) as preset only, event_value stays sole
event judgement authority. Entries a2ui-check /
ag-ui-check status-only. Zero deletion honest, face not
repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_a2ui_single_exit_entry_and_preset():
    src = _read("src/common/a2ui_status.py")
    assert '"pinned_version": "0.10.0"' in src
    assert "Apache-2.0" in src
    assert "sole" in src and "UI authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"a2ui-check": _run_a2ui_check' in gw
    assert '"a2ui-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "ci-agent-ui-poc-requirements" in wf
    assert "name: a2ui" in _read("oss-registry.yaml")
    req = _read("packaging/ci-agent-ui-poc-"
                "requirements.txt")
    assert "a2ui-core==0.10.0" in req
    assert "2c167313edf320824f8a1fc57589e4a76a67f8576" in req


def test_ag_ui_single_exit_entry_and_preset():
    src = _read("src/common/ag_ui_status.py")
    assert '"pinned_version": "1.0.1"' in src
    assert "Tawkit Inc." in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"ag-ui-check": _run_ag_ui_check' in gw
    assert '"ag-ui-check": (' in gw
    assert "name: ag-ui" in _read("oss-registry.yaml")
    req = _read("packaging/ci-agent-ui-poc-"
                "requirements.txt")
    assert "ag-ui-protocol==1.0.1" in req
    assert "aa265313a9f2ea2a94ca781a9cfaffca350d504d" in req


def test_status_probes_never_import_packages():
    for rel in ("src/common/a2ui_status.py",
                "src/common/ag_ui_status.py"):
        src = _read(rel)
        assert "find_spec" in src
        assert "import a2ui" not in src
        assert "import ag_ui" not in src
        assert "subprocess" not in src


def test_batch30_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 30" in sched
    assert "assistant-ui + anarlog" in sched
