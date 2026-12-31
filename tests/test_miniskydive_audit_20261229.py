"""MiniSkydive audit learnable: frame-change gating judgement.

Learned design (MiG-NJU/MiniSkydive, Apache-2.0): continuous screen
watch sends frames on change (grayscale-grid change estimate), not on
a fixed clock. Jarvis had frame bytes/observation judgement but no
change-ratio gate, so a live watch could only re-send every frame.
Judgement lives in screen_value, the screen sole authority.
"""
from src.common.screen_value import (
    frame_change_ratio_or_none,
    frame_grid_or_none,
    frame_worth_sending,
)

GRID = bytes([100] * 64 * 36)


def test_grid_exact_bounded():
    assert frame_grid_or_none(GRID) == tuple(GRID)
    assert frame_grid_or_none([0, 255]) == (0, 255)
    assert frame_grid_or_none([]) is None
    assert frame_grid_or_none([True]) is None
    assert frame_grid_or_none([256]) is None
    assert frame_grid_or_none("100") is None
    assert frame_grid_or_none(bytes(20000)) is None


def test_change_ratio():
    assert frame_change_ratio_or_none(GRID, GRID) == 0.0
    changed = bytearray(GRID)
    for i in range(0, len(changed), 2):
        changed[i] = 200
    assert frame_change_ratio_or_none(GRID, bytes(changed)) == 0.5
    # within cell delta reads unchanged
    near = bytes([105] * len(GRID))
    assert frame_change_ratio_or_none(GRID, near) == 0.0
    assert frame_change_ratio_or_none(GRID, GRID[:-1]) is None
    assert frame_change_ratio_or_none(GRID, "garbage") is None
    assert frame_change_ratio_or_none(GRID, GRID, cell_delta=True) is None


def test_worth_sending_never_drops_unjudgeable():
    assert frame_worth_sending(GRID, GRID) is False
    changed = bytes([200] * len(GRID))
    assert frame_worth_sending(GRID, changed) is True
    # garbage input / threshold: send, never silently drop a frame
    assert frame_worth_sending(GRID, None) is True
    assert frame_worth_sending(None, GRID) is True
    assert frame_worth_sending(GRID, GRID, threshold="0.01") is True
    assert frame_worth_sending(GRID, GRID, threshold=float("nan")) is True
