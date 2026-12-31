"""Agent S audit guard (2026-12-29).

Design learned from simular-ai/Agent-S (Apache-2.0): a grounding
model emits normalized 0..1000 coordinates that must be judged
before they become a click. Garbage coordinates refuse; they never
coerce (True->1, 1.9->1, "5"->5) into a real click point.
"""
import pytest

from src.common.screen_value import (
    grounding_point_to_pixel,
    judged_click_point,
)


def test_grounding_point_exact_conversion():
    assert grounding_point_to_pixel(0, 0, 1920, 1080) == (0, 0)
    assert grounding_point_to_pixel(500, 500, 1920, 1080) == (960, 540)
    assert grounding_point_to_pixel(1000, 1000, 1920, 1080) == (1919, 1079)


def test_grounding_point_garbage_refuses():
    for bad in [(True, 500), (1.9, 500), ("5", 500), (-1, 500),
                (1001, 500), (None, 500), (500, float("nan"))]:
        assert grounding_point_to_pixel(bad[0], bad[1], 1920, 1080) is None
    for bad_dim in [(0, 1080), (1920, -1), ("1920", 1080),
                    (True, 1080), (10 ** 9, 1080)]:
        assert grounding_point_to_pixel(500, 500, *bad_dim) is None


def test_judged_click_point_exact_only():
    assert judged_click_point(10, 20) == (10, 20)
    assert judged_click_point(0, 0) == (0, 0)
    for bad in [(True, 20), (1.9, 20), ("5", 20), (-3, 20),
                (10, None), (10 ** 9, 20)]:
        assert judged_click_point(*bad) is None


def test_controller_refuses_coerced_coordinates():
    from src.ai.desktop_control.controller import DesktopController
    from src.ai.desktop_control.models import VerificationFailedError

    class FakeDesktop:
        is_real_backend = True

        def __init__(self):
            self.moves = []

        def mouse_move(self, x, y):
            self.moves.append((x, y))

        def mouse_position(self):
            return self.moves[-1] if self.moves else (0, 0)

        def screenshot(self):
            return b"frame"

        def mouse_click(self, x, y, button="left"):
            self.moves.append((x, y))

        def mouse_scroll(self, dx, dy):
            pass

        def key_press(self, keys):
            pass

        def key_text(self, text):
            pass

    fake = FakeDesktop()
    ctl = DesktopController(desktop=fake, approver=lambda k, p: True)
    with pytest.raises(VerificationFailedError):
        ctl.mouse_move(True, 20)
    assert fake.moves == []
