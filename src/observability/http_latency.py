"""HTTP 请求计数与分端点延迟窗（轻量，无 prometheus 依赖）。

为什么独立成模块：``src.observability.metrics`` 顶层 import
prometheus_client（Windows 上构造 PlatformCollector 要拉 cmd /c ver，
实测 0.5-1.1s），网关把它的导入推迟到后台预热闲置窗；此前延迟窗
住在该模块里，于是预热完成前的真实请求全部不计数，``/v1/metrics``
的 http 段在冷启动/高负载下恒为 0（监控失明，CI 实测）。延迟窗本身
只是标准库有界内存结构，独立出来后网关中间件从第一个请求起就
如实计数；prometheus 家族仍走预热延迟导入，不回退冷启动优化。
``src.observability.metrics`` 再导出本模块名字，既有调用方不变。

Prometheus recorder/collector 的接线 holder 也住在这里（唯一权威）：
metrics 模块一被 import——exporter 第一次抓取或后台预热，任一先到——
就把 recorder 注册进来，网关中间件每请求读 holder。此前 recorder
只在预热步接线，而预热被推迟到首屏后空闲窗（最短 120s），于是
exporter 家族已活、计数却失明，404 告警规则永不 firing
（Deployed Stack run 51058227339 L5）。
"""

from __future__ import annotations

import threading
from collections import deque
from typing import Any, Callable, Dict, Optional

from src.common import observability_value as _ov
from src.common.percentile import percentile

__all__ = [
    "UNMATCHED_ENDPOINT_LABEL",
    "endpoint_template",
    "record_http_latency",
    "http_latency_snapshot",
    "reset_http_latency",
    "register_http_metrics_hooks",
    "http_prometheus_recorder",
    "metric_collector_getter",
]


# ----------------------------------------------------------------------------
# Prometheus 接线 holder（唯一权威，见模块 docstring）
# ----------------------------------------------------------------------------
# metrics 模块 import 时注册；注册前为 None，中间件跳过 prometheus
# 家族（延迟窗照常计数）。简单全局赋值在 CPython 下原子，请求路径
# 只读不加锁。register 允许传 None 仅供测试隔离/还原。
_http_prometheus_recorder: Optional[Callable[..., None]] = None
_metric_collector_getter: Optional[Callable[[], Any]] = None


def register_http_metrics_hooks(
    recorder: Optional[Callable[..., None]],
    collector_getter: Optional[Callable[[], Any]],
) -> None:
    """metrics 模块 import 时调用：recorder/collector 即刻接线。"""
    global _http_prometheus_recorder, _metric_collector_getter
    _http_prometheus_recorder = _ov.hook_or_none(recorder)
    _metric_collector_getter = _ov.hook_or_none(collector_getter)


def http_prometheus_recorder() -> Optional[Callable[..., None]]:
    """当前已接线的 prometheus HTTP recorder，未接线返回 None。"""
    return _http_prometheus_recorder


def metric_collector_getter() -> Optional[Callable[[], Any]]:
    """当前已接线的 MetricCollector getter，未接线返回 None。"""
    return _metric_collector_getter


# ----------------------------------------------------------------------------
# Bounded endpoint labels
# ----------------------------------------------------------------------------
# The 22-minute soak measured a metric-cardinality leak: labelling by the RAW
# request path meant every new id created a new ``(method, endpoint)`` label
# set -- 18 -> 23 combinations in 22 minutes, all of them dynamic-id paths
# (``GET /v1/goals/<id>``, ``POST /v1/goals/<id>/tasks/<id>/retry``), each
# costing 11 histogram bucket lines + 5 summary lines (~16 exposition lines) and
# ~8.4 KB of text, with process handles rising in lockstep (869 -> 912).
#
# Endpoint labels are therefore resolved from the MATCHED ROUTE TEMPLATE
# (e.g. ``/v1/goals/{goal_id}``), which has a fixed, bounded set of values
# regardless of how many ids are requested. Requests that match no route are
# folded into ONE sentinel, so probing arbitrary unknown paths cannot grow the
# label space either.
UNMATCHED_ENDPOINT_LABEL = "__unmatched__"


def endpoint_template(scope: Any) -> str:
    """Return a bounded ``endpoint`` label for the given ASGI scope.

    Starlette/FastAPI record the matched route object in ``scope["route"]``
    (``fastapi.routing.APIRoute.matches`` sets it for both full and partial
    matches), and ``route.path`` is the template with placeholders, not the
    concrete URL. Raw paths are never used for labels -- they embed unbounded
    identifiers.

    Unknown/unmatched paths converge on :data:`UNMATCHED_ENDPOINT_LABEL`.
    """
    try:
        route = scope.get("route")
        template = getattr(route, "path", None)
    except Exception:  # pragma: no cover - a malformed scope must not raise
        template = None
    return _ov.endpoint_label(template, UNMATCHED_ENDPOINT_LABEL)


# ============================================================
# Bounded in-memory per-endpoint latency summary (FULLMARKS Phase 4)
# ============================================================
# Prometheus 的 Histogram 只给桶计数，反推 p50/p95 需要扫桶且口径与
# ``generate_metrics()`` 的 exposition 耦合；``/v1/metrics``（JSON）要的是
# 一份直接可读的「分端点延迟摘要」，因此在这里另维护一份有界内存样本窗：
#
# * 键仍是 :func:`endpoint_template` 的路由模板（有界标签规则不变）；
# * 每个端点最多保留 ``_LATENCY_WINDOW`` 条最近延迟（毫秒），超了就丢最旧的；
# * 端点数超过 ``_LATENCY_MAX_ENDPOINTS`` 时不再开新桶，溢出记入
#   ``__other__``——标签空间永不无界增长；
# * 上限按真实路由规模定：OpenAPI 有 700+ 路径，200 桶会在预热后就把
#   大部分真实端点挤进 ``__other__``；1000 桶 × 200 样本的总样本上限
#   与旧口径（200 × 1000）相同，内存仍有界，p95 在 200 样本下仍可信。
# * 状态码按百位类聚合（``2xx``/``4xx``/``5xx``/``other``），只作计数。
# 全部计数重启归零，与本文件其他进程内指标同一口径。
_LATENCY_WINDOW = 200
_LATENCY_MAX_ENDPOINTS = 1000
_LATENCY_OTHER_ENDPOINT = "__other__"

_latency_lock = threading.Lock()
_latency_samples: Dict[str, deque] = {}
_latency_status_counts: Dict[str, int] = {}
_latency_total = 0


def record_http_latency(endpoint: str, status_code: int, duration_seconds: float) -> None:
    """把一次请求记入内存延迟窗（永不抛错，不拖垮请求路径）。"""
    global _latency_total
    # Only a real int status counts ("500"/500.9 never fabricate a
    # 5xx); garbage duration is no observation at all (NaN/inf/
    # negative previously entered the window and crashed snapshot).
    status_class = _ov.status_class(status_code)
    judged_duration = _ov.duration_seconds_or_none(duration_seconds)
    if judged_duration is None:
        return
    duration_ms = judged_duration * 1000.0
    endpoint = _ov.endpoint_label(endpoint, UNMATCHED_ENDPOINT_LABEL) \
        if endpoint != _LATENCY_OTHER_ENDPOINT else endpoint
    with _latency_lock:
        _latency_total += 1
        _latency_status_counts[status_class] = (
            _latency_status_counts.get(status_class, 0) + 1
        )
        samples = _latency_samples.get(endpoint)
        if samples is None:
            if len(_latency_samples) >= _LATENCY_MAX_ENDPOINTS:
                endpoint = _LATENCY_OTHER_ENDPOINT
                samples = _latency_samples.get(endpoint)
            if samples is None:
                samples = deque(maxlen=_LATENCY_WINDOW)
                _latency_samples[endpoint] = samples
        samples.append(duration_ms)


def _latency_summary(samples: deque) -> Dict[str, Any]:
    """一条端点的延迟摘要（毫秒；空窗返回全零计数）。"""
    ordered = sorted(
        v for v in samples
        if _ov.point_value_or_none(v) is not None and v >= 0)
    count = len(ordered)
    if count == 0:
        return {
            "count": 0,
            "avg_ms": 0.0,
            "p50_ms": 0.0,
            "p95_ms": 0.0,
            "p99_ms": 0.0,
            "max_ms": 0.0,
        }

    # 百分位归 src.common.percentile 单出口（numpy higher，与旧
    # int(p*n) 索引逐值等价）；非有限样本 typed error 不编造。
    return {
        "count": count,
        "avg_ms": round(sum(ordered) / count, 3),
        "p50_ms": round(percentile(ordered, 50, method="higher"), 3),
        "p95_ms": round(percentile(ordered, 95, method="higher"), 3),
        "p99_ms": round(percentile(ordered, 99, method="higher"), 3),
        "max_ms": round(float(ordered[-1]), 3),
    }


def http_latency_snapshot() -> Dict[str, Any]:
    """HTTP 请求计数与分端点延迟摘要（``/v1/metrics`` 的 ``http`` 段）。

    只读快照：复制后排序，不持有锁做重活；端点按请求数降序。
    """
    with _latency_lock:
        total = _latency_total
        by_status = dict(_latency_status_counts)
        frozen = {name: list(samples) for name, samples in _latency_samples.items()}
    endpoints = {
        name: _latency_summary(deque(samples))
        for name, samples in sorted(
            frozen.items(), key=lambda item: len(item[1]), reverse=True
        )
    }
    return {
        "total_requests": total,
        "by_status": by_status,
        "endpoints": endpoints,
    }


def reset_http_latency() -> None:
    """测试用：清零内存延迟窗（生产不调用）。"""
    global _latency_total
    with _latency_lock:
        _latency_total = 0
        _latency_status_counts.clear()
        _latency_samples.clear()
