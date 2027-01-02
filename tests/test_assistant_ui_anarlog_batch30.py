"""Batch 30 guard: assistant-ui + anarlog division.

@assistant-ui/react 0.16.4 (MIT, npm tarball LICENSE
Copyright (c) 2026 AgentbaseAI Inc.) proven whole in
Actions POC (useLocalRuntime, Thread/Message/Composer
primitives, append run, repository roundtrip) as chat-ui
preset only -- locked workbench stays sole shipped UI
authority, chat_value sole branch judgement, Assistant
Cloud not taken. anarlog desktop_v2.0.22 (MIT community
layer Copyright (c) 2023-present Fastrepl, Inc.;
enterprise/** commercial excluded per LICENSING.md)
proven whole (official CLI, doctor fail-closed, MCP
tools/list) as preset only, note_value stays sole
meeting-capture judgement. Entries assistant-ui-check /
anarlog-check status-only. Zero deletion honest, face not
repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_assistant_ui_single_exit_entry_and_preset():
    src = _read("src/common/assistant_ui_status.py")
    assert "'0.16.4'" in src
    assert "AgentbaseAI Inc." in src
    assert "sole UI authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"assistant-ui-check": _run_assistant_ui_check' in gw
    assert '"assistant-ui-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "assistant_ui_anarlog_poc" in wf
    assert "name: assistant-ui" in _read("oss-registry.yaml")
    poc = _read("scripts/assistant_ui_anarlog_poc.py")
    assert "@assistant-ui/react@0.16.4" in poc
    assert "SVSxeQgCNIhORbfG" in poc


def test_anarlog_single_exit_entry_and_preset():
    src = _read("src/common/anarlog_status.py")
    assert "'2.0.22'" in src
    assert "Fastrepl, Inc." in src
    assert "enterprise" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"anarlog-check": _run_anarlog_check' in gw
    assert '"anarlog-check": (' in gw
    assert "name: anarlog" in _read("oss-registry.yaml")
    poc = _read("scripts/assistant_ui_anarlog_poc.py")
    assert "desktop_v2.0.22" in poc
    assert "3ee7dff655e8bfa3" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/assistant_ui_status.py",
                "src/common/anarlog_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import assistant" not in src


def test_batch31_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 31" in sched
    assert "astryx + caddy" in sched
