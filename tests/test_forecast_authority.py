"""预测唯一权威差分测试（V5-V10提前B）。"""
import math

import pytest

from src.common.forecast import ForecastError, forecast_series


def test_empty_and_single():
    r = forecast_series([], steps=3)
    assert r.projected == [0.0, 0.0, 0.0] and r.confidence == 0.0
    r = forecast_series([5.0], steps=2)
    assert r.projected == [5.0, 5.0] and r.trend == "stable"


def test_linear_exact():
    r = forecast_series([10, 20, 30, 40], steps=2)
    assert r.projected == pytest.approx([50.0, 60.0])
    assert r.trend == "increasing" and r.slope == pytest.approx(10.0)
    assert r.confidence == pytest.approx(0.4)  # R2=1 * min(4/10,1)


def test_decreasing_clamped_nonnegative():
    r = forecast_series([40, 30, 20, 10], steps=3)
    assert r.trend == "decreasing"
    assert r.projected == pytest.approx([0.0, 0.0, 0.0])


def test_stable_flat():
    r = forecast_series([100.0] * 6)
    assert r.trend == "stable" and r.projected == pytest.approx([100.0])


@pytest.mark.parametrize("bad", [[math.nan], [math.inf], ["1"], [True], [None], "12", None, {"a": 1}])
def test_fail_closed_samples(bad):
    with pytest.raises(ForecastError):
        forecast_series(bad)


@pytest.mark.parametrize("steps", [0, -1, 1.5, True, "3"])
def test_fail_closed_steps(steps):
    with pytest.raises(ForecastError):
        forecast_series([1, 2], steps=steps)


def test_no_fabricated_variation():
    # 旧 CLI 编造 0.9+0.2*(i%5)/5 波动；恒定序列投影必须恒定
    r = forecast_series([10.0] * 10, steps=7)
    assert r.projected == pytest.approx([10.0]*7)
