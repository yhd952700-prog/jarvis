"""时间序列预测唯一权威单出口（TS 双引擎核心判定）。

V5-V10提前线B（主动预测+数字孪生）真替换：此前两处手写预测、
口径各异且编造——``src.cost.cost_tracker.forecast_cost`` 前后半
均值比 ±10% 定趋势、投影恒 avg×1.1/0.9/1.0（趋势幅度与真实
斜率无关）；``src.cli.cost_commands.get_forecast`` 均值乘编造
波动系数 ``0.9+0.2*(i%5)/5`` 造假日波动。两处均无置信/残差
依据，NaN/Inf 样本静默污染投影。

判定唯一权威现为 TS 核心 ``sidecar/src/series-forecast.ts``
（双引擎第二十四批 A 真移植，判定形态 Paperclip MIT
validators）：样本按时间序 x=0..n-1 最小二乘拟合
y=slope*x+intercept，投影为拟合线在未来步的取值（下限钳 0，
成本/用量类非负量纲）；趋势由斜率相对均值判定（每步斜率 >
均值 1% 为 increasing，< -1% 为 decreasing，否则 stable）；
置信由决定系数 R² 与样本量共同给出（n<2 置信 0、投影=样本
均值、趋势 stable，不编造）。本模块只做事实提取与适配：
样本/步数编码为 typed facts 进 IPC（字符串样本只送类型名，
不送内容），Python 判定（含 numpy 最小二乘）已删。

fail-closed：样本含非有限/非数值/bool、步数非正整数，一律
:class:`ForecastError`（核心拒绝文案逐字保留）；核心不可用
上抛，绝不本地编造投影、绝不回落手写公式。空集回零投影
（调用方既有契约）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List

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

    def __post_init__(self) -> None:
        # forecast-check-b: direct construction accepted a
        # bare-string projected, container trend (secret
        # included), NaN confidence and bool basis; only
        # the TS-emitted shape passes, judged in
        # forecast_value sole authority.
        from src.common.forecast_value import (
            forecast_verdict_or_none)

        verdict = forecast_verdict_or_none({
            "projected": self.projected,
            "historical_avg": self.historical_avg,
            "trend": self.trend,
            "confidence": self.confidence,
            "basis_points": self.basis_points,
            "slope": self.slope,
        })
        if verdict is None:
            raise ForecastError("预测结果不合法")
        for name, value in verdict.items():
            object.__setattr__(self, name, value)


def _steps_fact(steps: Any) -> Dict[str, Any]:
    """事实提取（非判定）：步数编码，内容不进 IPC。

    forecast-check 2026-12-27: container/string steps repr
    rode into IPC; judgement in forecast_value sole authority.
    """
    from src.common.forecast_value import forecast_steps_fact

    return forecast_steps_fact(steps)


def _values_facts(values: Any) -> Dict[str, Any]:
    """Bounded sample facts (forecast-check-b): the shared
    descriptive walk was unbounded and propagated evil
    iterable errors raw; judgement in forecast_value."""
    from src.common.forecast_value import (
        forecast_values_facts_or_none)

    facts = forecast_values_facts_or_none(values)
    if facts is None:
        raise ForecastError("预测样本不合法")
    return facts


def forecast_series(values: Iterable[Any], steps: Any = 1) -> ForecastResult:
    """按时间序样本预测未来 ``steps`` 步；空集零投影。

    判定唯一权威是 TS 核心 ``sidecar/src/series-forecast.ts``；
    本函数只提取事实与适配结果。非法样本/步数抛
    :class:`ForecastError`；核心不可用上抛（fail-closed），
    绝不编造投影。
    """
    from src.dual_engine.series_forecast import (
        GLOBAL_SPACE,
        SeriesForecastRefusalError,
        default_client,
    )

    params: Dict[str, Any] = {"steps": _steps_fact(steps)}
    params.update(_values_facts(values))
    try:
        result = default_client().call("forecast", GLOBAL_SPACE, params)
    except SeriesForecastRefusalError as exc:
        if exc.reason == "forecast_invalid":
            raise ForecastError(str(exc)) from exc
        raise
    # forecast-check 2026-12-27: tampered verdict backfill
    # char-split projected, rode container trend, accepted
    # NaN confidence; only the TS-emitted shape passes.
    from src.common.forecast_value import forecast_verdict_or_none

    verdict = forecast_verdict_or_none(result, expected_steps=steps)
    if verdict is None:
        raise ForecastError("预测判定结果不合法")
    return ForecastResult(
        projected=verdict["projected"],
        historical_avg=verdict["historical_avg"],
        trend=verdict["trend"],
        confidence=verdict["confidence"],
        basis_points=verdict["basis_points"],
        slope=verdict["slope"],
    )
