"""成功率判定唯一权威（V3 学习进化提前线，2026-12-19）。

为什么需要这一层：学习/进化判定此前是裸比较（observed > baseline），
小样本噪声即可判「改进」——3 次成功 2 次就宣称优于 50% 基线，纯属
自欺。V3 学习进化的地基是先有可信判定：给定成功/试验计数，用
Beta 后验（均匀先验 Beta(1,1)）算后验均值、95% 可信区间与
P(真实率 > 基线)，样本不足如实判 insufficient，绝不冒充改进。

底座：numpy（BSD-3，已在锁直接依赖）向量化数值积分，确定性网格
（无随机采样，同输入同输出）。本模块是全仓成功率/批准率判定的
唯一出口；进化基准守卫与学习成效展示都只认这里，禁止再手写
裸比较或 Wilson 公式第二实现。

fail-closed：计数非法（负数、成功>试验、bool、非整数、基线越界）
一律抛 ValueError；numpy 缺失抛 RuntimeError，不回落手写公式。
"""

from __future__ import annotations

import logging
import math
from typing import Any, Dict

logger = logging.getLogger("jarvis.common.rate_judgement")

__all__ = ["judge_rate", "MIN_TRIALS"]

#: 少于此试验数一律 insufficient（后验太宽，判定无意义）。
MIN_TRIALS = 10
#: P(率>基线) 达到此值才判 improved（单侧 95%）。
_IMPROVED_PROB = 0.95
#: P(率>基线) 不高于此值判 regressed。
_REGRESSED_PROB = 0.05
_GRID = 20001


def _check_count(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be int, got {type(value).__name__}")
    if value < 0:
        raise ValueError(f"{name} must be >= 0")
    return value


def judge_rate(successes: Any, trials: Any, baseline: Any = 0.5) -> Dict[str, Any]:
    """Beta 后验判定：successes/trials 是否可信地优于 baseline 率。

    返回 dict：rate（原始率，trials=0 时 None）、posterior_mean、
    ci_low/ci_high（95% 可信区间）、prob_above_baseline、
    verdict ∈ {improved, regressed, inconclusive, insufficient}。
    """
    s = _check_count("successes", successes)
    n = _check_count("trials", trials)
    if s > n:
        raise ValueError("successes must be <= trials")
    if isinstance(baseline, bool) or not isinstance(baseline, (int, float)):
        raise ValueError("baseline must be a number")
    base = float(baseline)
    if not math.isfinite(base) or not 0.0 <= base <= 1.0:
        raise ValueError("baseline must be within [0, 1]")

    try:
        import numpy as np
    except Exception as exc:  # fail-closed，不回落手写公式
        raise RuntimeError("numpy unavailable for rate judgement") from exc

    # Beta(1+s, 1+n-s) 后验密度，网格数值积分（log 域防溢出）。
    a, b = 1.0 + s, 1.0 + (n - s)
    x = np.linspace(0.0, 1.0, _GRID)
    with np.errstate(divide="ignore", invalid="ignore"):
        log_pdf = (a - 1.0) * np.log(x) + (b - 1.0) * np.log1p(-x)
    log_pdf[0] = log_pdf[1] if a > 1.0 else 0.0
    log_pdf[-1] = log_pdf[-2] if b > 1.0 else 0.0
    pdf = np.exp(log_pdf - log_pdf.max())
    cdf = np.cumsum(pdf)
    cdf /= cdf[-1]

    def _quantile(q: float) -> float:
        return float(x[int(np.searchsorted(cdf, q))])

    prob_above = float(1.0 - np.interp(base, x, cdf))
    if n < MIN_TRIALS:
        verdict = "insufficient"
    elif prob_above >= _IMPROVED_PROB:
        verdict = "improved"
    elif prob_above <= _REGRESSED_PROB:
        verdict = "regressed"
    else:
        verdict = "inconclusive"

    return {
        "successes": s,
        "trials": n,
        "baseline": base,
        "rate": (s / n) if n else None,
        "posterior_mean": a / (a + b),
        "ci_low": _quantile(0.025),
        "ci_high": _quantile(0.975),
        "prob_above_baseline": prob_above,
        "verdict": verdict,
    }
