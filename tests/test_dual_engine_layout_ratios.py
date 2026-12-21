"""Dual-engine layout ratios core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest

ENV = "JARVIS_RAKAZO_LAYOUT_ENABLED"


def _oneshot():
    from src.dual_engine.layout_ratios import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.layout_ratios as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_layout_ratios_through_ts_core(ts_core, monkeypatch):
    from src.integrations.rakazo.layout_ratios import (
        RakazoLayoutDisabled,
        clamp_roster_width,
        layout_config,
        layout_enabled,
        resolve_layout,
    )

    monkeypatch.delenv(ENV, raising=False)
    assert layout_enabled() is True
    out = resolve_layout(1440)
    assert out.mode == "desktop"
    assert out.roster_width == 316
    assert out.panel_width == 384
    assert out.panel_inline is True
    assert out.chat_width == 1440 - 316 - 384
    assert layout_config() == {
        "roster_default_width": 316,
        "roster_min_width": 256,
        "roster_max_width": 480,
        "roster_collapsed_width": 72,
        "panel_default_width": 384,
        "chat_min_width": 320,
        "mobile_breakpoint": 768,
    }
    assert clamp_roster_width(100) == 256
    assert clamp_roster_width(900) == 480
    mobile = resolve_layout(390)
    assert mobile.mode == "mobile"
    assert mobile.roster_overlay is True
    assert mobile.chat_width == 390
    # Huge widths stay exact (decimal-string int facts).
    huge = resolve_layout(10**30)
    assert huge.chat_width == 10**30 - 316 - 384
    monkeypatch.setenv(ENV, "0")
    assert layout_enabled() is False
    with pytest.raises(RakazoLayoutDisabled):
        resolve_layout(1440)
    # Clamp never consulted the flag in the deleted Python judgement.
    assert clamp_roster_width(320) == 320
    monkeypatch.setenv(ENV, "1")
    with pytest.raises(ValueError, match="viewport width must be positive"):
        resolve_layout(0)
    with pytest.raises(
            ValueError, match="roster width must be an integer"):
        clamp_roster_width("wide")
    with pytest.raises(
            ValueError, match="panel width must be an integer"):
        resolve_layout(1440, panel_width=None)


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.layout_ratios import LayoutRatiosRefusalError

    with pytest.raises(LayoutRatiosRefusalError):
        ts_core.call("config", "global_legacy", {"space_id": "other-space"})
