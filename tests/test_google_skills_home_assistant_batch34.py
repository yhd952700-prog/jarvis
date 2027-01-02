"""Batch 34 guard: google/skills + home-assistant division.

google/skills pinned commit 6b178b3d204f (Apache-2.0
verbatim LICENSE read at the pin, no NOTICE as read)
proven whole in Actions POC (index 243, 245 SKILL.md,
frontmatter name == directory, indexed files present, 9
plugin manifests) as preset only -- skill_frontmatter
sole frontmatter authority, Jarvis skill library sole
shipped skill authority, no bulk cloud/ads import.
homeassistant 2026.12.4 (Apache-2.0 verbatim wheel
LICENSE.md; docs CC BY-NC-SA and cloud subscription
never taken) proven whole offline in isolated Python
3.14.2 venv (core object, state machine, event bus,
service registry, 1600 manifests, oversize state
fail-closed) as preset only, automation_value sole home
automation admission authority. Entries
google-skills-check / home-assistant-check status-only.
Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_google_skills_single_exit_entry_and_preset():
    src = _read("src/common/google_skills_status.py")
    assert "'6b178b3d204f'" in src
    assert "Apache-2.0" in src
    assert "sole SKILL.md frontmatter authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"google-skills-check": _run_google_skills_check' in gw
    assert '"google-skills-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "google_skills_home_assistant_poc" in wf
    assert "name: google/skills" in _read("oss-registry.yaml")
    poc = _read("scripts/google_skills_home_assistant_poc.py")
    assert "6b178b3d204f26def0ba36df99090e288b3ed469" in poc


def test_home_assistant_single_exit_entry_and_preset():
    src = _read("src/common/home_assistant_status.py")
    assert "'2026.12.4'" in src
    assert "Apache-2.0" in src
    assert "sole home automation admission authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"home-assistant-check": _run_home_assistant_check' in gw
    assert '"home-assistant-check": (' in gw
    assert "name: homeassistant" in _read("oss-registry.yaml")
    req = _read("packaging/ci-skills-home-poc-requirements.txt")
    assert "homeassistant==2026.12.4" in req
    assert "6ae7df2b2a90bae19524e4b20333c69bc7823c" in req


def test_status_probes_never_run_packages():
    for rel in ("src/common/google_skills_status.py",
                "src/common/home_assistant_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import homeassistant" not in src


def test_batch35_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 35" in sched
    assert "last30days + leaflet" in sched
