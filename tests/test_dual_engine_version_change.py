"""Dual-engine version change core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.version_change import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def test_detect_via_ts_core():
    from src.intel.changes import detect_change

    client = _oneshot()
    first = detect_change(
        None, "v1.0.0", "a1b2c3", current_available=True, client=client)
    assert first.first_capture is True
    assert first.changed is False
    assert first.reason == "first_capture"

    previous = {"version": "v1.0.0", "commit_sha": "a1b2c3"}
    same = detect_change(
        previous, "v1.0.0", "a1b2c3", current_available=True, client=client)
    assert same.changed is False
    assert same.reason == "version_unchanged"

    moved = detect_change(
        previous, "v1.1.0", "d4e5f6", current_available=True, client=client)
    assert moved.changed is True
    assert moved.reason == "v1.0.0 -> v1.1.0"
    assert moved.previous_version == "v1.0.0"
    assert moved.current_commit == "d4e5f6"

    failed = detect_change(
        previous, None, None, current_available=False, client=client)
    assert failed.changed is False
    assert failed.reason == "current_unavailable"


def test_core_unavailable_fails_closed():
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.version_change import VersionChangeClient
    from src.intel.changes import detect_change

    def dead(_request):
        raise RuntimeError("sidecar down")

    client = VersionChangeClient(dead)
    with pytest.raises(SidecarUnavailableError):
        detect_change(
            {"version": "v1.0.0", "commit_sha": "a1b2c3"},
            "v1.1.0", "d4e5f6", current_available=True, client=client)


def test_space_claim_mismatch_refused():
    from src.dual_engine.version_change import VersionChangeRefusalError
    from src.intel.changes import detect_change

    client = _oneshot()
    with pytest.raises(VersionChangeRefusalError):
        client.call(
            "detect", "space-a",
            {"previous": None, "current_version": "v1",
             "current_commit": None, "current_available": True,
             "change_space_id": "space-b"})
    decision = detect_change(
        None, "v1", None, current_available=True,
        client=client, space_id="space-a")
    assert decision.first_capture is True
