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

import math
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List

__all__ = ["ForecastError", "ForecastResult", "forecast_series"]

_SAFE_INT = 2**53 - 1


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


def _steps_fact(steps: Any) -> Dict[str, Any]:
    """事实提取（非判定）：步数编码，拒绝文案 repr 由核心拼。"""
    if isinstance(steps, bool):
        return {"t": "bool", "repr": repr(steps)}
    if isinstance(steps, int):
        if abs(steps) <= _SAFE_INT:
            return {"t": "int", "v": steps}
        return {"t": "bigint", "text": str(steps)}
    return {"t": "other", "repr": repr(steps)}


def _element_fact(value: Any) -> Dict[str, Any]:
    """事实提取（非判定）：单样本编码，只送类型/数值，不送内容。"""
    if isinstance(value, bool):
        return {"t": "bool"}
    if isinstance(value, int):
        if abs(value) <= _SAFE_INT:
            return {"t": "number", "v": value}
        return {"t": "bigint", "text": str(value)}
    if isinstance(value, float):
        if math.isfinite(value):
            return {"t": "number", "v": value}
        return {"t": "nonfinite", "repr": repr(value)}
    if value is None:
        return {"t": "none"}
    if isinstance(value, str):
        return {"t": "str"}
    if isinstance(value, list):
        return {"t": "list"}
    if isinstance(value, dict):
        return {"t": "dict"}
    return {"t": "other", "type": type(value).__name__}


def _values_facts(values: Any) -> Dict[str, Any]:
    """事实提取（非判定）：序列形状 + 逐样本编码。"""
    if values is None:
        return {"values_kind": "none"}
    if isinstance(values, str):
        return {"values_kind": "str"}
    if isinstance(values, bytes):
        return {"values_kind": "bytes"}
    if isinstance(values, dict):
        return {"values_kind": "dict"}
    try:
        samples = [_element_fact(v) for v in values]
    except TypeError:
        return {
            "values_kind": "other",
            "values_type": type(values).__name__,
        }
    return {"values_kind": "sequence", "values": samples}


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
    return ForecastResult(
        projected=[float(v) for v in result["projected"]],
        historical_avg=float(result["historical_avg"]),
        trend=str(result["trend"]),
        confidence=float(result["confidence"]),
        basis_points=int(result["basis_points"]),
        slope=float(result["slope"]),
    )
