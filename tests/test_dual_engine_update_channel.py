"""Dual-engine update channel core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.update_channel import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.update_channel as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_channel_judges_through_ts_core(ts_core):
    from src.upgrade.channels import (
        eligible_releases,
        infer_channel,
        is_prerelease,
        normalize_channel,
        release_eligible,
    )

    assert normalize_channel(None) == "stable"
    assert normalize_channel(" TESTING ") == "testing"
    with pytest.raises(ValueError, match="更新通道无效：'beta'"):
        normalize_channel("beta")
    assert is_prerelease("2.1.0rc1") is True
    assert is_prerelease("2.1.0") is False
    assert is_prerelease("1.0+dev") is False
    assert infer_channel("2.1.0rc1") == "testing"
    assert infer_channel("2.1.0", "testing") == "testing"

    class Release:
        def __init__(self, version, channel=None):
            self.version = version
            self.channel = channel

    releases = [
        Release("2.0.0", "stable"),
        Release("2.1.0rc1", "stable"),
        Release("2.0.0", "Stable"),
        Release("2.0.0"),
    ]
    assert eligible_releases(releases, "stable") == [
        releases[0], releases[3]]
    assert eligible_releases(releases, "testing") == releases
    assert release_eligible(releases[1], "stable") is False
    # Empty list never validates the channel (old semantics).
    assert eligible_releases([], "beta") == []


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.update_channel as contract
    from src.upgrade.channels import normalize_channel

    class Down:
        def call(self, *args, **kwargs):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError, match="sidecar down"):
        normalize_channel("stable")


def test_space_envelope_guard(ts_core):
    from src.dual_engine.update_channel import UpdateChannelRefusalError

    with pytest.raises(UpdateChannelRefusalError) as exc:
        ts_core.call("normalize", "global_legacy", {
            "value": {"kind": "str", "value": "stable"},
            "update_channel_space_id": "other-space",
        })
    assert exc.value.reason == "space_mismatch"
