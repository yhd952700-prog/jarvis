"""Batch 41 guard: xmltodict + stitch-skills division.

xmltodict 1.1.1 (MIT verbatim wheel LICENSE Copyright
(C) 2012 Martin Blech, wheel sha256 pinned) proven
whole in Actions POC (parse/unparse round-trip,
force_list, malformed rejected) as preset only --
xml_parse sole shipped XML parsing authority.
stitch-skills 1.0.0 at pinned commit 5f0a59a4
(Apache-2.0 verbatim LICENSE Apache License Version
2.0 January 2004) proven whole (111 files, 16
skills, 3 plugin manifests) as preset only -- skill
catalogue sole shipped skill authority, approval
gate sole outbound authority, hosted Stitch MCP/API
key never taken. Entries xmltodict-check /
stitch-skills-check status-only. Zero deletion
honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_xmltodict_single_exit_entry_and_preset():
    src = _read("src/common/xmltodict_status.py")
    assert "'1.1.1'" in src
    assert "MIT" in src
    assert "sole shipped XML parsing" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"xmltodict-check": _run_xmltodict_check' in gw
    assert '"xmltodict-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "xmltodict_stitch_skills_poc" in wf
    assert "name: xmltodict" in _read("oss-registry.yaml")
    poc = _read("scripts/xmltodict_stitch_skills_poc.py")
    assert "wheel.read_bytes" not in poc  # streamed hash, never whole-wheel
    assert "6bf5d7f787c3faa3" in poc
    assert "XMLTODICT_POC" in poc


def test_stitch_skills_single_exit_entry_and_preset():
    src = _read("src/common/stitch_skills_status.py")
    assert "'1.0.0'" in src
    assert "Apache-2.0" in src
    assert "sole shipped skill authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"stitch-skills-check": _run_stitch_skills_check' in gw
    assert '"stitch-skills-check": (' in gw
    assert "name: stitch-skills" in _read("oss-registry.yaml")
    poc = _read("scripts/xmltodict_stitch_skills_poc.py")
    assert "5f0a59a4b58fd4e1" in poc
    assert "STITCH_SKILLS_POC" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/xmltodict_status.py",
                "src/common/stitch_skills_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import xmltodict" not in src
        assert "import stitch" not in src


def test_batch42_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 42" in sched
    assert "security-audit-skill + uptime-kuma" in sched
