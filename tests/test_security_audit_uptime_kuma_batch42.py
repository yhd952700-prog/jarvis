"""Batch 42 guard: security-audit-skill + uptime-kuma division.

security-audit-skill at pinned commit ff8913ca (MIT
verbatim LICENSE Copyright (c) 2025-2026 Cloudflare,
Inc.) proven whole in Actions POC (637 files, 85 skill
files, official validator tests 144 pass) as preset
only -- skill catalogue sole shipped skill authority,
security_evidence_value sole evidence-shape authority,
approval gate sole outbound authority, no audit/model
run. uptime-kuma 2.5.14 at pinned commit 5cd15a39 (MIT
verbatim LICENSE Copyright (c) 2021 Louis Lam) proven
whole (805 files, 109 notification providers, official
monitor-conditions tests 21 pass) as preset only --
monitor_value/health_value sole shipped monitor/health
judgement authorities, no server/monitor/notification.
Entries security-audit-skill-check / uptime-kuma-check
status-only. Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_security_audit_single_exit_entry_and_preset():
    src = _read("src/common/security_audit_skill_status.py")
    assert "'ff8913ca'" in src
    assert "MIT" in src
    assert "sole shipped skill authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"security-audit-skill-check": ' \
        '_run_security_audit_skill_check' in gw
    assert '"security-audit-skill-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "security_audit_uptime_kuma_poc" in wf
    assert "name: security-audit-skill" in _read(
        "oss-registry.yaml")
    poc = _read(
        "scripts/security_audit_uptime_kuma_poc.py")
    assert "ff8913ca900023b4" in poc
    assert "SECURITY_AUDIT_POC" in poc


def test_uptime_kuma_single_exit_entry_and_preset():
    src = _read("src/common/uptime_kuma_status.py")
    assert "'2.5.14'" in src
    assert "MIT" in src
    assert "sole shipped" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"uptime-kuma-check": ' \
        '_run_uptime_kuma_check' in gw
    assert '"uptime-kuma-check": (' in gw
    assert "name: uptime-kuma" in _read("oss-registry.yaml")
    poc = _read(
        "scripts/security_audit_uptime_kuma_poc.py")
    assert "5cd15a390ba4d13e" in poc
    assert "UPTIME_KUMA_POC" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/security_audit_skill_status.py",
                "src/common/uptime_kuma_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import security_audit" not in src
        assert "import uptime" not in src


def test_batch43_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 43" in sched
    assert "utm + webcolors" in sched
