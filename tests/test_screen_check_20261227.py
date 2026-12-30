"""screen-check 2026-12-27: screen producer shapes fail closed.

Probe-proved defects: ``is_real_backend="false"`` read as a real
backend (fake frame rendered as a live screen), capture_frame
converted list data to bytes / crashed on str / logged empty frames
ok+verified, capture_screenshot issued a click observation token for
empty/garbage frames, and an evil-__eq__ epoch+sha256 token passed
verify-before-click.  Expected-element re-observation likewise took
``supported="false"`` and evil-eq identity values as verified.
"""
from __future__ import annotations

import pytest

from src.ai.desktop_control.controller import DesktopController
from src.ai.desktop_control.models import VerificationFailedError

SECRET = "sk-screen-secret-1234567890"


class FakeDesktop:
    is_real_backend = False

    def __init__(self, data=b"frame-bytes", elements_payload=None):
        self._data = data
        self._elements_payload = elements_payload
        self.clicked = []

    def screenshot(self):
        return self._data

    def mouse_position(self):
        return (1, 2)

    def mouse_move(self, x, y):
        pass

    def mouse_click(self, x, y, button="left"):
        self.clicked.append((x, y))

    def mouse_scroll(self, dx, dy):
        pass

    def key_press(self, keys):
        pass

    def key_text(self, text):
        pass

    def read_foreground_elements(self):
        return self._elements_payload


class Evil:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


def test_false_string_real_flag_is_not_real():
    for flag in ("false", 1, "true", [True], {"real": True}):
        backend = FakeDesktop()
        backend.is_real_backend = flag
        ctl = DesktopController(desktop=backend, approver=lambda k, p: True)
        assert ctl.desktop_backend_real is False
    backend = FakeDesktop()
    backend.is_real_backend = True
    assert DesktopController(desktop=backend, approver=lambda k, p: True).desktop_backend_real is True

    class Exploding:
        @property
        def is_real_backend(self):
            raise RuntimeError(SECRET)

        def screenshot(self):
            return b"x"

        def mouse_position(self):
            return (0, 0)

        def mouse_move(self, x, y):
            pass

        def mouse_click(self, x, y, button="left"):
            pass

        def mouse_scroll(self, dx, dy):
            pass

        def key_press(self, keys):
            pass

        def key_text(self, text):
            pass

    assert DesktopController(desktop=Exploding()).desktop_backend_real is False


def test_capture_frame_garbage_never_fake_success():
    for data in ([137, 80, 78, 71], "hello", {"a": SECRET}, b"", None,
                 b"x" * (16 * 1024 * 1024 + 1)):
        ctl = DesktopController(desktop=FakeDesktop(data))
        assert ctl.capture_frame() == b""
        assert ctl.audit[-1].ok is False
        assert ctl.audit[-1].verified is False
        assert SECRET not in repr(ctl.audit[-1])
    ctl = DesktopController(desktop=FakeDesktop(b"real-frame"))
    assert ctl.capture_frame() == b"real-frame"
    assert ctl.audit[-1].ok is True and ctl.audit[-1].verified is True


def test_capture_screenshot_garbage_issues_no_token():
    for data in (b"", "x", None, {"k": SECRET},
                 b"x" * (16 * 1024 * 1024 + 1)):
        ctl = DesktopController(desktop=FakeDesktop(data))
        with pytest.raises(VerificationFailedError):
            ctl.capture_screenshot()
        assert ctl._observation is None
        assert SECRET not in repr(ctl.audit[-1])
    ctl = DesktopController(desktop=FakeDesktop(b"frame-bytes"))
    result = ctl.capture_screenshot()
    assert result.ok is True
    assert result.detail["bytes"] == len(b"frame-bytes")


def test_evil_eq_observation_token_never_clicks():
    backend = FakeDesktop(b"frame-bytes")
    ctl = DesktopController(desktop=backend, approver=lambda k, p: True)
    detail = ctl.capture_screenshot().detail
    for token in (
            {"epoch": Evil(), "sha256": Evil()},
            {"epoch": str(detail["observation_epoch"]),
             "sha256": detail["sha256"]},
            {"epoch": True, "sha256": detail["sha256"]},
            {"epoch": detail["observation_epoch"], "sha256": Evil()},
            {"epoch": detail["observation_epoch"],
             "sha256": detail["sha256"].upper()},
    ):
        ctl2_backend = FakeDesktop(b"frame-bytes")
        ctl2 = DesktopController(desktop=ctl2_backend, approver=lambda k, p: True)
        ctl2.capture_screenshot()
        with pytest.raises(VerificationFailedError):
            ctl2.mouse_click(1, 2, expected_observation=token)
        assert ctl2_backend.clicked == []
    # The genuine token still authorises exactly one click.
    ctl.mouse_click(1, 2, expected_observation={
        "epoch": detail["observation_epoch"], "sha256": detail["sha256"]})
    assert backend.clicked == [(1, 2)]


def test_expected_element_false_supported_and_evil_identity():
    payload = {"supported": "false", "elements": [{
        "automation_id": "ok-button", "control_type": "Button",
        "index": 0, "offscreen": False,
        "bounds": {"left": 0, "top": 0, "right": 100, "bottom": 100}}]}
    backend = FakeDesktop(b"frame-bytes", elements_payload=payload)
    ctl = DesktopController(desktop=backend, approver=lambda k, p: True)
    detail = ctl.capture_screenshot().detail
    with pytest.raises(VerificationFailedError):
        ctl.mouse_click(
            1, 2,
            expected_observation={
                "epoch": detail["observation_epoch"],
                "sha256": detail["sha256"]},
            expected_element={"automation_id": "ok-button"})
    assert backend.clicked == []

    payload["supported"] = True
    backend2 = FakeDesktop(b"frame-bytes", elements_payload=payload)
    ctl2 = DesktopController(desktop=backend2, approver=lambda k, p: True)
    detail2 = ctl2.capture_screenshot().detail
    with pytest.raises(VerificationFailedError):
        ctl2.mouse_click(
            1, 2,
            expected_observation={
                "epoch": detail2["observation_epoch"],
                "sha256": detail2["sha256"]},
            expected_element={"automation_id": Evil()})
    assert backend2.clicked == []

    # Genuine supported payload + exact identity still verifies.
    backend3 = FakeDesktop(b"frame-bytes", elements_payload=payload)
    ctl3 = DesktopController(desktop=backend3, approver=lambda k, p: True)
    detail3 = ctl3.capture_screenshot().detail
    ctl3.mouse_click(
        1, 2,
        expected_observation={
            "epoch": detail3["observation_epoch"],
            "sha256": detail3["sha256"]},
        expected_element={"automation_id": "ok-button"})
    assert backend3.clicked == [(1, 2)]


def test_screen_frame_closed_error_neutral_and_status_flags():
    from src.ai.desktop_control.service import (
        DesktopSessionService, SessionClosedError)

    svc = DesktopSessionService.__new__(DesktopSessionService)
    # Innocent minted shape: secret-shaped ids are refused at lookup
    # (fail-closed, shard39 guard) and never reach the closed branch.
    sid = "dcs_0123456789abcdef"
    svc._sessions = {sid: {"session_id": sid, "status": "closed",
                           "bot_key": "bot-1"}}
    with pytest.raises(SessionClosedError) as excinfo:
        svc.screen_frame(sid)
    assert sid not in str(excinfo.value)
    assert SECRET not in str(excinfo.value)
