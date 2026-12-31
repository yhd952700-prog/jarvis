"""进程内运维计数器（FULLMARKS Phase 4，metrics 线）。

为什么单独立一个叶模块
------------------------
``/v1/metrics`` 要暴露的几组计数，分散在三个互不相干的调用点：

* 审批决定 —— ``WorkflowRuntime.apply_approval_decision``（唯一漏斗）；
* 限流触发（429）—— ``RateLimiter.check_rate_limit``；
* HTTP 请求与分端点延迟 —— ``src/observability/metrics.py`` 的中间件钩子。

三处都不应直接 import ``health.py``（它是路由层，import 它会拖进整个
探针依赖图），而 ``health.py`` 反过来读计数时也不能触发业务 import。
本模块只依赖标准库，任何一方 import 都不会成环。

口径（与既有 ``identity_check_metrics`` 一致）
------------------------------------------------
* 全部计数**重启归零**：进程内内存计数，不落盘；
* 审批决定只在 ``decide_approval`` 原子提交成功后才 +1（重放/409 不计，
  exactly-once 与状态提交同一临界区）；
* 限流触发只在桶拒绝（``allowed is False``）时 +1，身份校验 503 不计入
  （那一路已有 ``identity_check_rejected_total``）。
"""

from __future__ import annotations

import threading
from typing import Dict

from src.common.metrics_value import counter_or_zero

_lock = threading.Lock()

_approval_approved = 0
_approval_rejected = 0
_rate_limit_triggered = 0


def note_approval_decision(decision: str) -> None:
    """记录一次已提交的审批决定；``decision`` 只能是 approved/rejected。"""
    global _approval_approved, _approval_rejected
    # metrics-check 20261227: tampered counter state reads 0 first,
    # never crashes the decision path or the snapshot sum.
    if decision == "approved":
        with _lock:
            _approval_approved = counter_or_zero(_approval_approved) + 1
    elif decision == "rejected":
        with _lock:
            _approval_rejected = counter_or_zero(_approval_rejected) + 1
    # 其他值静默丢弃：调用方已在入口处校验过，这里不再抛错拖垮决定流程。


def note_rate_limit_trigger() -> None:
    """记录一次限流拒绝（429）。"""
    global _rate_limit_triggered
    with _lock:
        _rate_limit_triggered = counter_or_zero(_rate_limit_triggered) + 1


def approval_decision_counts() -> Dict[str, int]:
    """审批决定计数快照（重启归零）。"""
    with _lock:
        approved = counter_or_zero(_approval_approved)
        rejected = counter_or_zero(_approval_rejected)
    return {
        "approved": approved,
        "rejected": rejected,
        "total_decided": approved + rejected,
    }


def rate_limit_triggered_total() -> int:
    """限流触发总次数（重启归零）。"""
    with _lock:
        return counter_or_zero(_rate_limit_triggered)


def reset_metrics_counters() -> None:
    """测试用：清零全部计数（生产不调用）。"""
    global _approval_approved, _approval_rejected, _rate_limit_triggered
    with _lock:
        _approval_approved = 0
        _approval_rejected = 0
        _rate_limit_triggered = 0
