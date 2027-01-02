"""Batch 31 guard: astryx + caddy division.

@astryxdesign/core 0.7.37 (MIT, npm tarball LICENSE in
@astryxdesign/cli Copyright (c) 2026 Meta Platforms,
Inc.; lab/canary never taken) proven whole in Actions
POC (Theme neutral dark, Button/Badge/Card render,
click run, CLI component list) as design-system preset
only -- locked workbench stays sole shipped UI
authority, render_value sole component judgement.
caddy v2.11.9 (Apache-2.0 verbatim tarball LICENSE)
proven whole (version, list-modules, adapt, validate,
loopback respond + reverse_proxy, bad config
fail-closed) as preset only, proxy_value stays sole
HTTPS-exposure judgement, shipped gateway sole server
authority. Entries astryx-check / caddy-check
status-only. Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_astryx_single_exit_entry_and_preset():
    src = _read("src/common/astryx_status.py")
    assert "'0.7.37'" in src
    assert "Meta Platforms, Inc." in src
    assert "sole shipped UI authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"astryx-check": _run_astryx_check' in gw
    assert '"astryx-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "astryx_caddy_poc" in wf
    assert "name: astryx" in _read("oss-registry.yaml")
    poc = _read("scripts/astryx_caddy_poc.py")
    assert "@astryxdesign/core@0.7.37" in poc
    assert "YWUhldZ9qNn7lkgM" in poc


def test_caddy_single_exit_entry_and_preset():
    src = _read("src/common/caddy_status.py")
    assert "'2.11.9'" in src
    assert "Apache-2.0" in src
    assert "sole" in src and "server authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"caddy-check": _run_caddy_check' in gw
    assert '"caddy-check": (' in gw
    assert "name: caddy" in _read("oss-registry.yaml")
    poc = _read("scripts/astryx_caddy_poc.py")
    assert "v2.11.9" in poc
    assert "5b8cb7faf8726a20" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/astryx_status.py",
                "src/common/caddy_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import astryx" not in src
        assert "import caddy" not in src


def test_batch32_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 32" in sched
    assert "caveman + conductor" in sched
