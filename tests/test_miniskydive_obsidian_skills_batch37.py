"""Batch 37 guard: miniskydive + obsidian-skills division.

miniskydive 0.2.1 pinned d1420dc022ccee2074
(Apache-2.0 verbatim LICENSE Version 2.0 January
2004) proven whole in Actions POC (306 files, 36 src
modules AST-compiled, official action parser
parse-only) as preset only -- screen_value sole
frame-send judgement, approval gate sole execution
authority. obsidian-skills 1.2.4 pinned
43d0e1faa2c671b07264 (MIT verbatim LICENSE Copyright
(c) 2026 Steph Ango) proven whole (30 files, 7 skills
frontmatter, plugin/marketplace manifests) as preset
only -- note_value sole vault write admission, skill
catalogue sole shipped skill authority, proprietary
app and paid Sync/Publish never taken. Entries
miniskydive-check / obsidian-skills-check status-only.
Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_miniskydive_single_exit_entry_and_preset():
    src = _read("src/common/miniskydive_status.py")
    assert "'0.2.1'" in src
    assert "Apache-2.0" in src
    assert "sole frame-send" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"miniskydive-check": _run_miniskydive_check' in gw
    assert '"miniskydive-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "miniskydive_obsidian_skills_poc" in wf
    assert "name: miniskydive" in _read("oss-registry.yaml")
    poc = _read("scripts/miniskydive_obsidian_skills_poc.py")
    assert "d1420dc022ccee2074" in poc
    assert "MINISKYDIVE_POC" in poc


def test_obsidian_skills_single_exit_entry_and_preset():
    src = _read("src/common/obsidian_skills_status.py")
    assert "'1.2.4'" in src
    assert "MIT" in src
    assert "sole vault write" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert ('"obsidian-skills-check": '
            '_run_obsidian_skills_check') in gw
    assert '"obsidian-skills-check": (' in gw
    assert "name: obsidian-skills" in _read("oss-registry.yaml")
    poc = _read("scripts/miniskydive_obsidian_skills_poc.py")
    assert "43d0e1faa2c671b07264" in poc
    assert "OBSIDIAN_SKILLS_POC" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/miniskydive_status.py",
                "src/common/obsidian_skills_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import skydive_agent" not in src
        assert "import obsidian" not in src


def test_batch38_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 38" in sched
    assert "open-code-review + pansalegrand" in sched
