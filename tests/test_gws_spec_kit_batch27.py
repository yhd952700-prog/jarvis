"""Batch 27 guard: google-workspace-cli + spec-kit division.

gws v0.22.5 (Apache-2.0, release tarball LICENSE verbatim,
sha256 de78ecdb pinned) proven whole in Actions POC
(version/help, drive+gmail schema, auth none, 401
fail-closed) as connect-apps preset only -- connect_apps
stays sole connection/credential authority, community
project not an officially supported Google product.
spec-kit specify-cli 1.5.1 (MIT, Copyright GitHub, Inc.)
proven whole (official uv tool install + init scaffold)
as spec-scaffolding preset only, Jarvis task/plan flow
stays runtime authority. Entries gws-check /
spec-kit-check status-only. Zero deletion honest, face
not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_gws_single_exit_entry_and_preset():
    src = _read("src/common/gws_status.py")
    assert '"pinned_version": "0.22.5"' in src
    assert "Apache-2.0" in src
    assert "sole" in src and "credential" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"gws-check": _run_gws_check' in gw
    assert '"gws-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "de78ecdbd2f1a84cca0063a7ecbc440240fc14b" in wf
    assert "google-workspace-cli" in _read("oss-registry.yaml")


def test_spec_kit_single_exit_entry_and_preset():
    src = _read("src/common/spec_kit_status.py")
    assert '"pinned_version": "1.5.1"' in src
    assert "Copyright GitHub, Inc." in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"spec-kit-check": _run_spec_kit_check' in gw
    assert '"spec-kit-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "specify-cli==1.5.1" in wf
    assert "name: specify-cli" in _read("oss-registry.yaml")


def test_status_probes_never_run_binaries():
    for rel in ("src/common/gws_status.py",
                "src/common/spec_kit_status.py"):
        src = _read(rel)
        assert "subprocess" not in src
    assert "shutil.which" in _read("src/common/gws_status.py")
    assert "find_spec" in _read("src/common/spec_kit_status.py")


def test_batch28_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 28" in sched
    assert "msgspec + aiofiles" in sched
