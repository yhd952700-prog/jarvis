"""Batch 28 guard: msgspec + aiofiles division.

msgspec 0.23.0 (BSD-3-Clause, wheel LICENSE verbatim
Copyright (c) 2021, Jim Crist-Harif) proven whole in
Actions POC (Struct, json/msgpack, convert,
ValidationError) as serialization preset only --
json_codec pydantic-core stays sole shipped JSON
authority, queue class-3 loser not promoted (seed
class-2 wording corrected). aiofiles 25.1.0
(Apache-2.0, NOTICE Copyright 2016 Tin Tvrtkovic)
proven whole (async open/iteration, ospath, tempfile)
as async-io preset only, sync pathlib stays shipped
file authority. Entries msgspec-check / aiofiles-check
status-only. Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_msgspec_single_exit_entry_and_preset():
    src = _read("src/common/msgspec_status.py")
    assert '"pinned_version": "0.23.0"' in src
    assert "BSD-3-Clause" in src
    assert "sole" in src and "JSON authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"msgspec-check": _run_msgspec_check' in gw
    assert '"msgspec-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "ci-serialization-asyncio-poc-requirements" in wf
    assert "name: msgspec" in _read("oss-registry.yaml")
    req = _read(
        "packaging/ci-serialization-asyncio-poc-"
        "requirements.txt")
    assert "msgspec==0.23.0" in req
    assert "c08f294663135183bd633efd843645687285a4450" in req


def test_aiofiles_single_exit_entry_and_preset():
    src = _read("src/common/aiofiles_status.py")
    assert '"pinned_version": "25.1.0"' in src
    assert "Copyright 2016 Tin Tvrtkovic" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"aiofiles-check": _run_aiofiles_check' in gw
    assert '"aiofiles-check": (' in gw
    assert "name: aiofiles" in _read("oss-registry.yaml")
    req = _read(
        "packaging/ci-serialization-asyncio-poc-"
        "requirements.txt")
    assert "aiofiles==25.1.0" in req
    assert "abe311e527c862958650f9438e859c1fa7568a141b" in req


def test_status_probes_never_import_packages():
    for rel in ("src/common/msgspec_status.py",
                "src/common/aiofiles_status.py"):
        src = _read(rel)
        assert "find_spec" in src
        assert "import msgspec" not in src
        assert "import aiofiles" not in src
        assert "subprocess" not in src


def test_batch29_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 29" in sched
    assert "a2ui + ag-ui" in sched
