"""clock-check-b guards: residual injected-clock surfaces.

Probes before fix: desktop observation NaN clock never expired
(click authorised forever), str/raising clock crashed verify;
host-command approval NaN clock issued NaN created/expires,
negative/bool clock issued 1970 tickets that still granted,
str/raising crashed request; provider breaker NaN clock cooled
forever while snapshot said not cooling, str/raising crashed;
observers raising clock crashed observe.
"""
import math

import pytest

from src.ai.desktop_control.controller import DesktopController
from src.ai.host_command.approval import ApprovalInterface
from src.ai.host_command.models import HostCommandRequest
from src.ai.providers import ProviderHealthRegistry
from src.automation.observe import FakeWindowObserver
from src.computer.backends.fake import FakeComputerBackend

GARBAGE = [lambda: float("nan"), lambda: float("inf"),
           lambda: "x", lambda: {"secret": "x"}, lambda: True,
           lambda: -5.0, lambda: 1 / 0, "not-callable", None]


def _desktop(clock):
    desktop = FakeComputerBackend()
    return desktop, DesktopController(
        desktop, FakeComputerBackend(),
        approver=lambda k, p: True, clock=clock)


def test_desktop_garbage_clock_click_still_ttl_bounded():
    for clock in GARBAGE:
        desktop, controller = _desktop(clock)
        detail = controller.capture_screenshot().detail
        issued = controller._observation["issued_at"]
        assert isinstance(issued, float) and math.isfinite(issued)
        assert issued >= 0
        token = {"epoch": detail["observation_epoch"],
                 "sha256": detail["sha256"]}
        # Tampered/aged issued_at must expire, never authorise.
        controller._observation["issued_at"] = issued - 10_000
        with pytest.raises(Exception):
            controller.mouse_click(7, 8, expected_observation=token)
        assert [e for e in desktop.log if e["op"] == "click"] == []


def test_desktop_valid_fake_clock_unchanged():
    now = [1000.0]
    desktop, controller = _desktop(lambda: now[0])
    detail = controller.capture_screenshot().detail
    token = {"epoch": detail["observation_epoch"],
             "sha256": detail["sha256"]}
    assert controller.mouse_click(7, 8, expected_observation=token).ok


def _req():
    return HostCommandRequest(command="echo hi", actor="bot1",
                              adapter="shell")


def test_host_approval_garbage_clock_fail_closed():
    for clock in GARBAGE[:-1]:  # None = not injected, real clock
        iface = ApprovalInterface(now_fn=clock)
        with pytest.raises(ValueError):
            iface.request(_req(), "why")
        assert iface._pending == {}


def test_host_approval_clock_dies_after_request_no_grant():
    now = [1_700_000_000.0]
    iface = ApprovalInterface(now_fn=lambda: now[0])
    ar = iface.request(_req(), "why")
    now[0] = float("nan")
    assert iface.grant(ar.approval_id, by="human") is False
    assert ar.status != "granted"


def test_host_approval_valid_clock_unchanged():
    now = [1_700_000_000.0]
    iface = ApprovalInterface(now_fn=lambda: now[0])
    ar = iface.request(_req(), "why")
    assert ar.created_at == now[0]
    assert iface.grant(ar.approval_id, by="human") is True


def test_provider_breaker_garbage_clock_no_crash_no_forever_cool():
    for clock in GARBAGE:
        reg = ProviderHealthRegistry(
            failure_threshold=1, base_cooldown_seconds=60, clock=clock)
        reg.record_failure("k")
        snap = reg.snapshot()
        assert snap[0]["cooling_down"] is True
        assert 0 < snap[0]["cooldown_remaining_seconds"] <= 60
        assert reg.allow("k") is False


def test_provider_breaker_valid_fake_clock_unchanged():
    now = [100.0]
    reg = ProviderHealthRegistry(
        failure_threshold=1, base_cooldown_seconds=60,
        clock=lambda: now[0])
    reg.record_failure("k")
    assert reg.allow("k") is False
    now[0] += 61
    assert reg.allow("k") is True


def test_observer_raising_clock_falls_back():
    for clock in GARBAGE:
        obs = FakeWindowObserver(clock=clock).observe()
        assert isinstance(obs.captured_at, float)
        assert math.isfinite(obs.captured_at) and obs.captured_at > 0
