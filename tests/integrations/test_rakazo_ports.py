"""Rakazo layout-ratio design-port contract tests (flag default off)."""

import pytest

from src.integrations.rakazo import (
    RakazoLayoutDisabled,
    clamp_roster_width,
    layout_enabled,
    resolve_layout,
)

ENV = "JARVIS_RAKAZO_LAYOUT_ENABLED"


@pytest.fixture()
def enabled(monkeypatch):
    monkeypatch.setenv(ENV, "1")


def test_flag_defaults_on(monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    assert layout_enabled() is True
    assert resolve_layout(1440)
    monkeypatch.setenv(ENV, "0")
    assert layout_enabled() is False
    with pytest.raises(RakazoLayoutDisabled):
        resolve_layout(1440)


def test_desktop_defaults(enabled):
    result = resolve_layout(1440)
    assert result.mode == "desktop"
    assert result.roster_width == 316
    assert result.panel_width == 384
    assert result.panel_inline is True
    assert result.chat_width == 1440 - 316 - 384
    assert result.chat_meets_min is True


def test_roster_drag_clamped(enabled):
    assert clamp_roster_width(100) == 256
    assert clamp_roster_width(900) == 480
    assert clamp_roster_width(320) == 320
    assert resolve_layout(1600, roster_width=900).roster_width == 480


def test_roster_collapsed_72(enabled):
    result = resolve_layout(1200, roster_collapsed=True)
    assert result.roster_width == 72
    assert result.chat_width == 1200 - 72 - 384


def test_panel_overlays_before_chat_squeezed(enabled):
    # 1024 - 316 - 384 = 324 would pass; 1000 leaves 300 < 320 floor.
    result = resolve_layout(1000)
    assert result.panel_inline is False
    assert result.panel_overlay is True
    assert result.chat_width == 1000 - 316
    assert result.chat_meets_min is True


def test_roster_collapses_before_chat_squeezed(enabled):
    # Panel already overlay; 799 - 480 = 319 < 320 floor, roster collapses.
    result = resolve_layout(799, roster_width=480)
    assert result.panel_inline is False
    assert result.roster_width == 72
    assert result.chat_width == 799 - 72
    assert result.chat_meets_min is True


def test_panel_closed_frees_chat(enabled):
    result = resolve_layout(900, panel_open=False)
    assert result.panel_inline is False
    assert result.panel_overlay is False
    assert result.chat_width == 900 - 316


def test_mobile_overlay_drawer(enabled):
    result = resolve_layout(390)
    assert result.mode == "mobile"
    assert result.roster_overlay is True
    assert result.panel_inline is False
    assert result.panel_overlay is True
    assert result.chat_width == 390
    assert result.chat_meets_min is True


def test_mobile_tiny_viewport_honest_below_min(enabled):
    result = resolve_layout(280)
    assert result.mode == "mobile"
    assert result.chat_width == 280
    assert result.chat_meets_min is False


def test_invalid_inputs(enabled):
    with pytest.raises(ValueError):
        resolve_layout(0)
    with pytest.raises(ValueError):
        resolve_layout(1440, panel_width=0)
    with pytest.raises(ValueError):
        clamp_roster_width("wide")
