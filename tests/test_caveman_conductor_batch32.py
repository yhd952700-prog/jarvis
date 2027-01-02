"""Batch 32 guard: caveman + conductor division.

@caveman-ai/cli 5.1.0 (Apache-2.0 verbatim npm tarball
LICENSE, NOTICE Copyright 2026 Julius Brussee; Caveman
Cloud never taken) proven whole in Actions POC
(version, help, status, tools, setup --install
checksum-verified binaries, toon round-trip, compress
metering, unknown command refused) as preset only --
context_value sole compression-fidelity judgement.
conductor-python 2.1.0 (Apache-2.0 verbatim python-sdk
v2.1.0 LICENSE; Orkes SaaS never taken) proven whole
offline (workflow builder SIMPLE+HUMAN, serialisation
round-trip, TaskDef retry/timeout, execute fail-closed)
as preset only, workflow_value stays sole resume
judgement, shipped scheduler sole workflow authority.
Entries caveman-check / conductor-check status-only.
Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_caveman_single_exit_entry_and_preset():
    src = _read("src/common/caveman_status.py")
    assert "'5.1.0'" in src
    assert "Julius Brussee" in src
    assert "compression-fidelity" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"caveman-check": _run_caveman_check' in gw
    assert '"caveman-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "caveman_conductor_poc" in wf
    assert "name: caveman" in _read("oss-registry.yaml")
    poc = _read("scripts/caveman_conductor_poc.py")
    assert "@caveman-ai/cli@5.1.0" in poc
    assert "yLKXjT3N4tqO" in poc


def test_conductor_single_exit_entry_and_preset():
    src = _read("src/common/conductor_status.py")
    assert "'2.1.0'" in src
    assert "Apache-2.0" in src
    assert "sole" in src and "workflow authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"conductor-check": _run_conductor_check' in gw
    assert '"conductor-check": (' in gw
    assert "name: conductor" in _read("oss-registry.yaml")
    req = _read(
        "packaging/ci-skills-workflow-poc-requirements.txt")
    assert "conductor-python==2.1.0" in req
    assert "668605b34af755390c3f17e4ab7e5117" in req


def test_status_probes_never_run_packages():
    for rel in ("src/common/caveman_status.py",
                "src/common/conductor_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import caveman" not in src
        assert "import conductor" not in src


def test_batch33_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 33" in sched
    assert "excalidraw + geopy" in sched
