"""情景推演唯一权威单出口（委托 numpy 蒙特卡洛）。

V3-V10 下一档 D（推演模拟，Hughes 2026-12-19 令）：此前仓库无
情景推演面——报价/选供应商只能比静态单价，汇率波动、次品返工、
交期不确定全靠拍脑袋；预测已有 ``src.common.forecast``（numpy
最小二乘）与百分位 ``src.common.percentile`` 唯一权威，本模块不
造第二预测/百分位，只补蒙特卡洛情景对比。

推演委托 numpy（BSD，锁 2.5.4，pyproject 直接声明已在位，与
forecast/percentile 同底座）``Generator`` 为唯一权威：每方案抽样
``trials`` 次，单价按对数正态波动（volatility=相对标准差）、
次品率按 Beta 分布抽样（均值=defect_rate，浓度固定 50）、交期
按正态抽样（下限钳 0）；总成本 = 数量×单价×(1+次品率)+固定费。
输出每方案成本 p10/p50/p90（经 percentile 单出口）、均值、
成为最便宜的概率、交期达标概率（给了 deadline 时）与风险分
（p90/p50 相对展宽，越大越险）。同 seed 结果逐字可复现。

fail-closed：方案为空/重名、数值非有限/bool/负成本、次品率
不在 [0,1]、trials 非正整数或超上限，一律 :class:`ScenarioError`；
numpy 缺失抛 ``ImportError`` 不回落手写抽样（回落即第二权威）。
推演只给对比与风险，不替 Hughes 做决定、不自动下单。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from .percentile import percentile

__all__ = ["ScenarioError", "ScenarioOption", "ScenarioResult",
           "simulate_scenarios"]

_MAX_TRIALS = 200_000
_BETA_CONCENTRATION = 50.0


class ScenarioError(ValueError):
    """推演契约非法（fail-closed）。"""


@dataclass(frozen=True)
class ScenarioOption:
    name: str
    unit_cost: float
    quantity: float = 1.0
    fixed_cost: float = 0.0
    lead_days: float = 0.0
    lead_std_days: float = 0.0
    defect_rate: float = 0.0
    volatility: float = 0.0  # 单价相对波动（0=价格锁定）


@dataclass(frozen=True)
class ScenarioResult:
    name: str
    cost_p10: float
    cost_p50: float
    cost_p90: float
    cost_mean: float
    prob_cheapest: float
    prob_on_time: Optional[float]
    risk_spread: float  # p90/p50 - 1，越大越险


def _num(value: Any, label: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScenarioError(f"{label}不是数值：{type(value).__name__}")
    try:
        number = float(value)
    except OverflowError:
        raise ScenarioError(f"{label}超出 float 范围") from None
    if not math.isfinite(number):
        raise ScenarioError(f"{label}不是有限数：{value!r}")
    if number < minimum:
        raise ScenarioError(f"{label}不能小于 {minimum}：{number}")
    return number


def _validate(opt: ScenarioOption) -> ScenarioOption:
    if not isinstance(opt, ScenarioOption):
        raise ScenarioError(f"方案不是 ScenarioOption：{type(opt).__name__}")
    name = str(opt.name or "").strip()
    if not name:
        raise ScenarioError("方案名不能为空")
    defect = _num(opt.defect_rate, "次品率")
    if defect > 1.0:
        raise ScenarioError(f"次品率不能大于 1：{defect}")
    quantity = _num(opt.quantity, "数量")
    if quantity <= 0:
        raise ScenarioError("数量必须为正")
    return ScenarioOption(
        name=name,
        unit_cost=_num(opt.unit_cost, "单价"),
        quantity=quantity,
        fixed_cost=_num(opt.fixed_cost, "固定费"),
        lead_days=_num(opt.lead_days, "交期天数"),
        lead_std_days=_num(opt.lead_std_days, "交期波动"),
        defect_rate=defect,
        volatility=_num(opt.volatility, "价格波动"),
    )


def simulate_scenarios(
    options: Sequence[ScenarioOption],
    *,
    trials: Any = 10_000,
    seed: Any = 42,
    deadline_days: Any = None,
) -> List[ScenarioResult]:
    """多方案蒙特卡洛对比；同 seed 可复现。非法输入 fail-closed。"""
    if isinstance(trials, bool) or not isinstance(trials, int) \
            or trials < 1 or trials > _MAX_TRIALS:
        raise ScenarioError(f"抽样次数须 1..{_MAX_TRIALS} 整数：{trials!r}")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ScenarioError(f"seed 须非负整数：{seed!r}")
    deadline = None
    if deadline_days is not None:
        deadline = _num(deadline_days, "交期期限")
    if options is None or isinstance(options, (str, bytes, dict)):
        raise ScenarioError("方案不是序列")
    opts = [_validate(o) for o in options]
    if not opts:
        raise ScenarioError("至少给一个方案")
    names = [o.name for o in opts]
    if len(set(names)) != len(names):
        raise ScenarioError("方案名不能重复")

    import numpy as np

    rng = np.random.default_rng(seed)
    costs: List[Any] = []
    leads: List[Any] = []
    for o in opts:
        if o.volatility > 0:
            sigma = math.sqrt(math.log1p(o.volatility ** 2))
            price = o.unit_cost * rng.lognormal(
                mean=-0.5 * sigma ** 2, sigma=sigma, size=trials)
        else:
            price = np.full(trials, o.unit_cost)
        if o.defect_rate > 0:
            a = o.defect_rate * _BETA_CONCENTRATION
            b = (1.0 - o.defect_rate) * _BETA_CONCENTRATION
            defect = rng.beta(a, b, size=trials)
        else:
            defect = np.zeros(trials)
        costs.append(o.quantity * price * (1.0 + defect) + o.fixed_cost)
        if o.lead_std_days > 0:
            leads.append(np.maximum(
                rng.normal(o.lead_days, o.lead_std_days, size=trials), 0.0))
        else:
            leads.append(np.full(trials, o.lead_days))

    stacked = np.vstack(costs)
    cheapest = np.argmin(stacked, axis=0)
    results: List[ScenarioResult] = []
    for i, o in enumerate(opts):
        samples = costs[i].tolist()
        p10 = percentile(samples, 10)
        p50 = percentile(samples, 50)
        p90 = percentile(samples, 90)
        results.append(ScenarioResult(
            name=o.name,
            cost_p10=round(p10, 4),
            cost_p50=round(p50, 4),
            cost_p90=round(p90, 4),
            cost_mean=round(float(np.mean(costs[i])), 4),
            prob_cheapest=round(float(np.mean(cheapest == i)), 4),
            prob_on_time=(round(float(np.mean(leads[i] <= deadline)), 4)
                          if deadline is not None else None),
            risk_spread=round(p90 / p50 - 1.0, 4) if p50 > 0 else 0.0,
        ))
    return results


def result_to_dict(r: ScenarioResult) -> Dict[str, Any]:
    return {
        "name": r.name, "cost_p10": r.cost_p10, "cost_p50": r.cost_p50,
        "cost_p90": r.cost_p90, "cost_mean": r.cost_mean,
        "prob_cheapest": r.prob_cheapest,
        "prob_on_time": r.prob_on_time, "risk_spread": r.risk_spread,
    }
