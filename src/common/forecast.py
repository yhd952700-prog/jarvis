"""时间序列预测唯一权威单出口（委托 numpy 最小二乘）。

V5-V10提前线B（主动预测+数字孪生）真替换：此前两处手写预测、
口径各异且编造——``src.cost.cost_tracker.forecast_cost`` 前后半
均值比 ±10% 定趋势、投影恒 avg×1.1/0.9/1.0（趋势幅度与真实
斜率无关）；``src.cli.cost_commands.get_forecast`` 均值乘编造
波动系数 ``0.9+0.2*(i%5)/5`` 造假日波动。两处均无置信/残差
依据，NaN/Inf 样本静默污染投影。

现预测委托 numpy（BSD，锁 2.5.4，pyproject 直接声明已在位，
百分位/余弦面同底座）``lstsq`` 线性最小二乘为唯一权威：
样本按时间序 x=0..n-1 拟合 y=slope*x+intercept，投影为拟合线
在未来步的取值（下限钳 0，成本/用量类非负量纲）；趋势由斜率
相对均值判定（每步斜率 > 均值 1% 为 increasing，< -1% 为
decreasing，否则 stable）；置信由决定系数 R² 与样本量共同给出
（n<2 置信 0、投影=样本均值、趋势 stable，不编造）。

fail-closed：样本含非有限/非数值/bool、步数非正整数，一律
:class:`ForecastError`；numpy 缺失抛 ``ImportError`` 不回落手写
公式（回落即第二权威）。空集回零投影（调用方既有契约）。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, List

__all__ = ["ForecastError", "ForecastResult", "forecast_series"]


class ForecastError(ValueError):
    """预测契约非法（fail-closed）。"""


@dataclass(frozen=True)
class ForecastResult:
    projected: List[float]  # 未来 steps 步投影（非负钳制）
    historical_avg: float
    trend: str  # increasing / decreasing / stable
    confidence: float  # 0..1
    basis_points: int
    slope: float


def _finite_number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ForecastError(f"样本不是数值：{type(value).__name__}")
    try:
        number = float(value)
    except OverflowError:
        raise ForecastError("样本超出 float 范围") from None
    if not math.isfinite(number):
        raise ForecastError(f"样本不是有限数：{value!r}")
    return number


def forecast_series(values: Iterable[Any], steps: Any = 1) -> ForecastResult:
    """按时间序样本预测未来 ``steps`` 步；空集零投影。

    非法样本/步数抛 :class:`ForecastError`；numpy 缺失抛
    ``ImportError`` 不回落。
    """
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
        raise ForecastError(f"预测步数须正整数：{steps!r}")
    if values is None or isinstance(values, (str, bytes, dict)):
        raise ForecastError(f"样本不是数值序列：{type(values).__name__}")
    try:
        samples = [_finite_number(v) for v in values]
    except TypeError:
        raise ForecastError(
            f"样本不是数值序列：{type(values).__name__}"
        ) from None
    n = len(samples)
    if n == 0:
        return ForecastResult([0.0] * steps, 0.0, "stable", 0.0, 0, 0.0)
    avg = sum(samples) / n
    if n == 1:
        return ForecastResult(
            [max(samples[0], 0.0)] * steps, avg, "stable", 0.0, 1, 0.0
        )

    import numpy as np

    x = np.arange(n, dtype=float)
    y = np.asarray(samples, dtype=float)
    design = np.vstack([x, np.ones(n)]).T
    slope, intercept = (float(v) for v in np.linalg.lstsq(design, y, rcond=None)[0])
    fitted = slope * x + intercept
    ss_res = float(np.sum((y - fitted) ** 2))
    ss_tot = float(np.sum((y - avg) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    confidence = round(max(0.0, min(r2, 1.0)) * min(n / 10.0, 1.0), 4)
    rel = slope / avg if avg != 0 else (0.0 if slope == 0 else math.copysign(1.0, slope))
    trend = "increasing" if rel > 0.01 else "decreasing" if rel < -0.01 else "stable"
    projected = [
        max(slope * (n + i) + intercept, 0.0) for i in range(steps)
    ]
    return ForecastResult(projected, avg, trend, confidence, n, slope)
