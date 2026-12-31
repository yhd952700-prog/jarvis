"""
Prometheus Metrics for Jarvis AI OS

Provides standardized metrics for:
- HTTP/API requests
- AI Provider operations
- Agent/Employee coordination
- Goal→Task Graph execution
- System resources
"""

from prometheus_client import (
    CollectorRegistry, Counter, Gauge, Histogram, generate_latest)
import threading
import time
from collections import deque
from typing import Any, Dict, Optional

from src.common import metrics_value as _mv
from src.common import gauge_value as _gv
from src.common.percentile import percentile
from src.observability.http_latency import (  # noqa: E402
    UNMATCHED_ENDPOINT_LABEL,
    endpoint_template,
    http_latency_snapshot,
    record_http_latency as _record_http_latency,
    register_http_metrics_hooks as _register_http_metrics_hooks,
    reset_http_latency,
)


# Create custom registry
REGISTRY = CollectorRegistry()

# ============================================================
# HTTP/API Metrics
# ============================================================

http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status'],
    registry=REGISTRY
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency in seconds',
    ['method', 'endpoint'],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
    registry=REGISTRY
)

http_request_size_bytes = Histogram(
    'http_request_size_bytes',
    'HTTP request size in bytes',
    ['method', 'endpoint'],
    buckets=[100, 1000, 10000, 100000, 1000000],
    registry=REGISTRY
)

http_response_size_bytes = Histogram(
    'http_response_size_bytes',
    'HTTP response size in bytes',
    ['method', 'endpoint'],
    buckets=[100, 1000, 10000, 100000, 1000000],
    registry=REGISTRY
)


# ----------------------------------------------------------------------------
# Bounded endpoint labels + in-memory latency window
# ----------------------------------------------------------------------------
# 唯一权威在 src.observability.http_latency（轻量模块，网关中间件从
# 第一个请求起计数，不等 prometheus 预热）；这里再导出保持既有
# import 路径与数值口径不变，不留第二份计数状态。

# 再导出面（K 片拆分后旧 import 路径不变）：显式 __all__ 声明，
# 不是未用 import。
__all__ = [
    "UNMATCHED_ENDPOINT_LABEL",
    "endpoint_template",
    "http_latency_snapshot",
    "reset_http_latency",
]


def record_http_prometheus(method: str, scope: Any, status_code: int,
                           duration_seconds: float) -> None:
    """只喂 prometheus 家族（网关中间件经 holder 调用）。

    延迟窗由中间件经 http_latency.record_http_latency 无条件喂入，
    这里绝不重复记延迟窗，否则接线后每请求双计。
    """
    endpoint = _mv.label(endpoint_template(scope), "__unmatched__", _mv.MAX_ENDPOINT)
    method = _mv.label(method)
    status = _mv.status_code_or_none(status_code)
    http_requests_total.labels(
        method=method, endpoint=endpoint,
        status=str(status) if status is not None else "unknown",
    ).inc()
    duration = _mv.duration_or_none(duration_seconds)
    if duration is not None:
        http_request_duration_seconds.labels(
            method=method, endpoint=endpoint
        ).observe(duration)


def record_http_request(method: str, scope: Any, status_code: int,
                        duration_seconds: float) -> None:
    """Feed the HTTP request metrics using the scope's route template.

    直接调用方（测试/复现脚本）的完整入口：prometheus 家族 + 延迟窗
    一次喂齐。网关中间件不走这里（它分开喂：延迟窗无条件、prometheus
    经 holder 接线后），避免双计。
    """
    record_http_prometheus(method, scope, status_code, duration_seconds)
    _record_http_latency(
        endpoint_template(scope), status_code, duration_seconds)


# ============================================================
# AI Provider Metrics
# ============================================================

provider_requests_total = Counter(
    'provider_requests_total',
    'Total AI provider requests',
    ['provider', 'model', 'status'],
    registry=REGISTRY
)

provider_request_duration_seconds = Histogram(
    'provider_request_duration_seconds',
    'AI provider request latency in seconds',
    ['provider', 'model'],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
    registry=REGISTRY
)

provider_tokens_total = Counter(
    'provider_tokens_total',
    'Total tokens consumed',
    ['provider', 'model', 'type'],  # type: prompt, completion, total
    registry=REGISTRY
)

provider_errors_total = Counter(
    'provider_errors_total',
    'Total provider errors',
    ['provider', 'model', 'error_type'],
    registry=REGISTRY
)

provider_up = Gauge(
    'provider_up',
    'Provider availability (1=up, 0=down)',
    ['provider'],
    registry=REGISTRY
)

provider_active_requests = Gauge(
    'provider_active_requests',
    'Number of active provider requests',
    ['provider'],
    registry=REGISTRY
)


# ============================================================
# Agent/Employee Metrics
# ============================================================

agent_tasks_total = Counter(
    'agent_tasks_total',
    'Total agent tasks',
    ['agent_type', 'status'],  # status: started, completed, failed
    registry=REGISTRY
)

agent_task_duration_seconds = Histogram(
    'agent_task_duration_seconds',
    'Agent task execution duration',
    ['agent_type'],
    buckets=[0.1, 0.5, 1.0, 5.0, 10.0, 30.0, 60.0, 300.0],
    registry=REGISTRY
)

agent_coordination_total = Counter(
    'agent_coordination_total',
    'Total agent coordination events',
    ['coordination_type', 'status'],  # type: distribute, aggregate, broadcast
    registry=REGISTRY
)

agent_coordination_failures_total = Counter(
    'agent_coordination_failures_total',
    'Agent coordination failures',
    ['coordination_type'],
    registry=REGISTRY
)

employee_active_agents = Gauge(
    'employee_active_agents',
    'Number of active agents in employee',
    ['employee_name'],
    registry=REGISTRY
)

employee_kpi_success_rate = Gauge(
    'employee_kpi_success_rate',
    'Employee task success rate (0-100)',
    ['employee_name'],
    registry=REGISTRY
)


# ============================================================
# Goal→Task Graph Metrics
# ============================================================

goal_decompositions_total = Counter(
    'goal_decompositions_total',
    'Total goal decompositions',
    ['status'],  # success, partial, failed
    registry=REGISTRY
)

goal_decomposition_duration_seconds = Histogram(
    'goal_decomposition_duration_seconds',
    'Goal decomposition latency',
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
    registry=REGISTRY
)

goal_tasks_generated = Histogram(
    'goal_tasks_generated',
    'Number of tasks generated per goal decomposition',
    buckets=[1, 2, 3, 5, 10, 20, 50, 100],
    registry=REGISTRY
)

task_execution_total = Counter(
    'task_execution_total',
    'Total task executions',
    ['task_type', 'status'],
    registry=REGISTRY
)

task_execution_duration_seconds = Histogram(
    'task_execution_duration_seconds',
    'Task execution duration',
    ['task_type'],
    buckets=[0.1, 0.5, 1.0, 5.0, 10.0, 30.0, 60.0, 300.0],
    registry=REGISTRY
)

task_queue_depth = Gauge(
    'task_queue_depth',
    'Current task queue depth',
    ['queue_name'],
    registry=REGISTRY
)

task_dependencies_resolved = Counter(
    'task_dependencies_resolved_total',
    'Total task dependencies resolved',
    ['status'],  # resolved, failed
    registry=REGISTRY
)


# ============================================================
# System Resource Metrics
# ============================================================

process_cpu_seconds_total = Counter(
    'process_cpu_seconds_total',
    'Total CPU time used by process',
    registry=REGISTRY
)

process_memory_bytes = Gauge(
    'process_memory_bytes',
    'Process memory usage in bytes',
    ['type'],  # rss, vms
    registry=REGISTRY
)

process_open_fds = Gauge(
    'process_open_fds',
    'Number of open file descriptors',
    registry=REGISTRY
)

process_threads = Gauge(
    'process_threads',
    'Number of threads',
    registry=REGISTRY
)


# ============================================================
# Helper Functions / Decorators
# ============================================================


def track_http_request(method: str, endpoint: str, status: int, duration: float,
                       request_size: int = 0, response_size: int = 0):
    """Track HTTP request metrics (shapes judged by metrics_value)."""
    method = _mv.label(method)
    endpoint = _mv.label(endpoint, "__unmatched__", _mv.MAX_ENDPOINT)
    code = _mv.status_code_or_none(status)
    http_requests_total.labels(
        method=method, endpoint=endpoint,
        status=str(code) if code is not None else "unknown").inc()
    dur = _mv.duration_or_none(duration)
    if dur is not None:
        http_request_duration_seconds.labels(
            method=method, endpoint=endpoint).observe(dur)
    req = _mv.count_or_zero(request_size)
    if req:
        http_request_size_bytes.labels(
            method=method, endpoint=endpoint).observe(req)
    resp = _mv.count_or_zero(response_size)
    if resp:
        http_response_size_bytes.labels(
            method=method, endpoint=endpoint).observe(resp)


def track_provider_request(provider: str, model: str, status: str, duration: float,
                           prompt_tokens: int = 0, completion_tokens: int = 0):
    """Track AI provider request metrics (shapes judged)."""
    provider = _mv.label(provider)
    model = _mv.label(model)
    provider_requests_total.labels(
        provider=provider, model=model, status=_mv.label(status)).inc()
    dur = _mv.duration_or_none(duration)
    if dur is not None:
        provider_request_duration_seconds.labels(
            provider=provider, model=model).observe(dur)
    prompt = _mv.count_or_zero(prompt_tokens)
    completion = _mv.count_or_zero(completion_tokens)
    if prompt:
        provider_tokens_total.labels(
            provider=provider, model=model, type='prompt').inc(prompt)
    if completion:
        provider_tokens_total.labels(
            provider=provider, model=model, type='completion').inc(completion)
    if prompt or completion:
        provider_tokens_total.labels(
            provider=provider, model=model, type='total').inc(
            prompt + completion)


def track_provider_error(provider: str, model: str, error_type: str):
    """Track provider error."""
    provider_errors_total.labels(
        provider=_mv.label(provider), model=_mv.label(model),
        error_type=_mv.label(error_type)).inc()


def set_provider_availability(provider: str, available: bool):
    """Set provider availability; only a real True reads up."""
    provider_up.labels(provider=_mv.label(provider)).set(
        1 if _mv.flag(available) else 0)


def track_agent_task(agent_type: str, status: str, duration: float = None):
    """Track agent task."""
    agent_type = _mv.label(agent_type)
    agent_tasks_total.labels(
        agent_type=agent_type, status=_mv.label(status)).inc()
    dur = _mv.duration_or_none(duration)
    if dur is not None:
        agent_task_duration_seconds.labels(agent_type=agent_type).observe(dur)


def track_coordination(coord_type: str, status: str, failed: bool = False):
    """Track agent coordination event; only real True is a failure."""
    coord_type = _mv.label(coord_type)
    agent_coordination_total.labels(
        coordination_type=coord_type, status=_mv.label(status)).inc()
    if _mv.flag(failed):
        agent_coordination_failures_total.labels(
            coordination_type=coord_type).inc()


def track_goal_decomposition(status: str, duration: float, task_count: int):
    """Track goal decomposition."""
    goal_decompositions_total.labels(status=_mv.label(status)).inc()
    dur = _mv.duration_or_none(duration)
    if dur is not None:
        goal_decomposition_duration_seconds.observe(dur)
    count = _mv.count_or_zero(task_count)
    if count:
        goal_tasks_generated.observe(count)


def track_task_execution(task_type: str, status: str, duration: float = None):
    """Track task execution."""
    task_type = _mv.label(task_type)
    task_execution_total.labels(
        task_type=task_type, status=_mv.label(status)).inc()
    dur = _mv.duration_or_none(duration)
    if dur is not None:
        task_execution_duration_seconds.labels(task_type=task_type).observe(dur)


def set_queue_depth(queue_name: str, depth: int):
    """Set task queue depth; garbage depth never sets the gauge."""
    value = _mv.gauge_or_none(depth)
    if value is not None:
        task_queue_depth.labels(queue_name=_mv.label(queue_name)).set(value)


def set_employee_agents(employee_name: str, count: int):
    """Set active agent count for employee."""
    value = _mv.gauge_or_none(count)
    if value is not None:
        employee_active_agents.labels(
            employee_name=_mv.label(employee_name)).set(value)


def set_employee_success_rate(employee_name: str, rate: float):
    """Set employee success rate (clamped 0..100)."""
    value = _mv.rate_or_none(rate)
    if value is not None:
        employee_kpi_success_rate.labels(
            employee_name=_mv.label(employee_name)).set(value)


# ============================================================
# Executor Fence / Coordinator Metrics (UBX-005 observability)
# ============================================================
# These surface the human-sovereignty-critical executor fence (the default-DENY
# autonomous-action gate) into Prometheus so operators can see denials, liveness
# failures, backend outages, and concurrent-executor pressure. Every emitter is
# best-effort: a metrics failure must NEVER break the fence path.

executor_fence_denials_total = Counter(
    'executor_fence_denials_total',
    'Total executor-fence denials (default-deny outcomes), labelled by reason',
    ['reason'],
    registry=REGISTRY,
)

executor_fence_enforce_seconds = Histogram(
    'executor_fence_enforce_seconds',
    'Executor fence enforce() latency in seconds (the per-action gate)',
    buckets=[0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5],
    registry=REGISTRY,
)

executor_fence_active_leases = Gauge(
    'executor_fence_active_leases',
    'Number of currently-active (non-stale) executor leases',
    registry=REGISTRY,
)

executor_fence_epoch = Gauge(
    'executor_fence_epoch',
    'Current executor-fence logical era/epoch in effect',
    registry=REGISTRY,
)

executor_fence_heartbeat_failures_total = Counter(
    'executor_fence_heartbeat_failures_total',
    'Executor fence heartbeat failures (liveness lost or backend error)',
    registry=REGISTRY,
)

executor_fence_backend_errors_total = Counter(
    'executor_fence_backend_errors_total',
    'Executor fence coordination-backend failures that forced a fail-closed deny',
    registry=REGISTRY,
)

executor_fence_renew_failures_total = Counter(
    'executor_fence_renew_failures_total',
    'Executor fence renew() failures (stale lease or backend error)',
    registry=REGISTRY,
)

coordinator_admission_contention_total = Counter(
    'coordinator_admission_contention_total',
    'Coordinator admission-section contention (retry attempts under max_executors)',
    registry=REGISTRY,
)

# G8/G9 fail-open observability: whether the *production* executor fence is
# actually installed in this process. ``attach_default_executor_fence()`` failing
# at boot used to be invisible (one ERROR log, boot continues, metric families
# absent) -- an operator scraping Prometheus saw a fully instrumented service
# that was silently running autonomous actions UN-FENCED.
# 0 does NOT mean "the fence is not needed": it means "not installed". A
# deployment that legitimately leaves the gate unarmed is reported separately by
# /v1/ready (armed=False) and must not be conflated with this signal.
jarvis_executor_fence_installed = Gauge(
    'jarvis_executor_fence_installed',
    'Executor-fence installation state (1=default production fence attached, '
    '0=NOT attached -- autonomous actions may be running un-fenced)',
    registry=REGISTRY,
)

jarvis_executor_fence_install_failures_total = Counter(
    'jarvis_executor_fence_install_failures_total',
    'Total failures to attach the default production executor fence at boot '
    '(each one left the process un-fenced unless startup aborted)',
    registry=REGISTRY,
)


def _safe_metric(fn) -> None:
    """fence 指标包装唯一判定（backend-five22）：指标永不抛异常。"""
    try:
        fn()
    except Exception:  # pragma: no cover - metrics must never raise
        pass


def set_fence_installed(installed: bool) -> None:
    """Set the executor-fence installation gauge (1 attached / 0 not attached)."""
    _safe_metric(lambda: jarvis_executor_fence_installed.set(
        1 if _mv.flag(installed) else 0))


def record_fence_install_failure() -> None:
    """Count one failed attempt to attach the default executor fence."""
    _safe_metric(lambda: jarvis_executor_fence_install_failures_total.inc())


def record_fence_denial(reason: str) -> None:
    """Record one executor-fence denial, labelled by its reason class name."""
    _safe_metric(lambda: executor_fence_denials_total.labels(
        reason=_mv.label(reason)).inc())


def observe_fence_enforce(duration: float) -> None:
    """Record the latency of a single enforce() call."""
    dur = _mv.duration_or_none(duration)
    if dur is not None:
        _safe_metric(lambda: executor_fence_enforce_seconds.observe(dur))


def set_fence_active_leases(n: int) -> None:
    """Set the gauge of currently-active executor leases."""
    value = _mv.gauge_or_none(n)
    if value is not None:
        _safe_metric(lambda: executor_fence_active_leases.set(value))


def set_fence_epoch(epoch: int) -> None:
    """Set the gauge of the current executor-fence era/epoch."""
    value = _mv.gauge_or_none(epoch)
    if value is not None:
        _safe_metric(lambda: executor_fence_epoch.set(value))


def record_fence_heartbeat_failure() -> None:
    """Record one executor-fence heartbeat failure."""
    _safe_metric(lambda: executor_fence_heartbeat_failures_total.inc())


def record_fence_backend_error() -> None:
    """Record one coordination-backend failure that forced a fail-closed deny."""
    _safe_metric(lambda: executor_fence_backend_errors_total.inc())


def record_fence_renew_failure() -> None:
    """Record one executor-fence renew() failure."""
    _safe_metric(lambda: executor_fence_renew_failures_total.inc())


def record_coordinator_admission_contention() -> None:
    """Record one coordinator admission-section contention event."""
    _safe_metric(lambda: coordinator_admission_contention_total.inc())


# ============================================================
# Context Managers for Easy Tracking
# ============================================================


class TrackProviderRequest:
    """Context manager to track provider request metrics."""

    def __init__(self, provider: str, model: str):
        self.provider = provider
        self.model = model
        self.start_time = None
        self.status = 'success'
        self._entered_label = None

    def __enter__(self):
        self.start_time = time.time()
        # Snapshot the label: mutating provider mid-flight must not
        # inc one series and dec another (gauge going negative).
        self._entered_label = _mv.label(self.provider)
        provider_active_requests.labels(
            provider=self._entered_label).inc()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._entered_label is None:
            return False  # exit without enter / double exit: no dec
        label, self._entered_label = self._entered_label, None
        start = _gv.start_time_or_none(self.start_time)
        duration = max(0.0, time.time() - start) if start is not None else 0.0
        provider_active_requests.labels(provider=label).dec()

        if exc_type is not None:
            self.status = 'error'
            track_provider_error(self.provider, self.model, exc_type.__name__)

        track_provider_request(self.provider, self.model, self.status, duration)
        return False


class TrackAgentTask:
    """Context manager to track agent task metrics."""

    def __init__(self, agent_type: str):
        self.agent_type = agent_type
        self.start_time = None
        self.status = 'completed'

    def __enter__(self):
        self.start_time = time.time()
        track_agent_task(self.agent_type, 'started')
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (time.time() - self.start_time
                    if self.start_time is not None else 0.0)
        if exc_type is not None:
            self.status = 'failed'
        track_agent_task(self.agent_type, self.status, duration)
        return False


class TrackGoalDecomposition:
    """Context manager to track goal decomposition metrics."""

    def __init__(self):
        self.start_time = None
        self.status = 'success'
        self.task_count = 0

    def __enter__(self):
        self.start_time = time.time()
        return self

    def set_task_count(self, count: int):
        self.task_count = count

    def set_status(self, status: str):
        self.status = status

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (time.time() - self.start_time
                    if self.start_time is not None else 0.0)
        if exc_type is not None:
            self.status = 'failed'
        track_goal_decomposition(self.status, duration, self.task_count)
        return False


# ============================================================
# Metrics Export
# ============================================================


def get_metrics_registry() -> CollectorRegistry:
    """Get the metrics registry for Prometheus exposition."""
    return REGISTRY


def generate_metrics() -> bytes:
    """Generate Prometheus metrics output."""
    # Bound at import: a later sys.modules stub must not
    # shadow the exposition authority mid-process.
    return generate_latest(REGISTRY)


# ============================================================
# Real metric emitters for the alert engine (OB / blocker #3)
# ============================================================
# The production alert rules (install_production_rules) reference metrics
# error_rate_percent / memory_usage_percent / cpu_usage_percent /
# latency_p99_ms / service_heartbeat_interval / audit_log_lag_seconds /
# audit_write_failing. Until
# now nothing produced those names, so evaluate_all() was inert. The classes
# below are the HONEST emitters: every value is measured from the real process
# / OS / audit store. No value is invented or hard-coded to "look healthy".
#
# psutil is the sole authority for RSS/CPU sampling via
# src/common/system_metrics (global-expansion batch 20 shard B deleted the
# handwritten platform fallbacks, which reported
# peak RSS as current and process CPU as host CPU).


# 百分位归 src.common.percentile 单出口（numpy nearest，与旧 round
# 最近秩逐值等价：p99 恒为窗内真实成员、绝不插值编造；空窗回 0.0）。


class MetricCollector:
    """Thread-safe collector of the 7 real metrics feeding the alert engine.

    ``record_request`` is called by the gateway HTTP middleware for every
    completed response. ``collect_snapshot`` computes the current value of each
    of the 7 metrics against real sources. A daemon thread in the gateway
    lifespan drives ``collect_snapshot`` -> ``AlertManager.evaluate_all`` every
    15s.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._total_requests = 0
        self._count_2xx = 0
        self._count_4xx = 0
        self._count_5xx = 0
        # Bounded rolling window of recent request latencies in seconds.
        self._latencies: "deque[float]" = deque(maxlen=200)
        # Heartbeat: time of the last successful collect_snapshot() tick.
        self._last_heartbeat = time.time()
        # Probe traffic is counted separately, never into the user error rate:
        # a probe 503 means "the service is busy answering a probe", not "a
        # user request failed". Mixing them produced a false CRITICAL
        # (error_rate_percent 50.0) while the service was perfectly healthy.
        self._probe_requests = 0
        self._probe_5xx = 0

    # -- ingestion ----------------------------------------------------------

    def record_request(
        self, duration_seconds: float, status_code: int, is_probe: bool = False
    ) -> None:
        """Record one completed HTTP response. Fail-safe: never raises.

        ``is_probe`` marks health/ready/metrics and other operator probe
        surfaces. Their status is tracked in ``probe_stats()`` only, so a
        busy probe can never be read as a failing user request. Prometheus
        still labels these per endpoint, so probe failures stay observable.
        """
        code = _mv.status_code_or_none(status_code)
        if code is None:
            return
        dur = _mv.duration_or_none(duration_seconds)
        with self._lock:
            if _mv.flag(is_probe):
                self._probe_requests += 1
                if 500 <= code < 600:
                    self._probe_5xx += 1
                return
            self._total_requests += 1
            if 200 <= code < 300:
                self._count_2xx += 1
            elif 400 <= code < 600:
                if 500 <= code < 600:
                    self._count_5xx += 1
                self._count_4xx += 1
            if dur is not None:
                self._latencies.append(dur)

    def probe_stats(self) -> Dict[str, int]:
        """Probe-only counters (separate class, not part of the error rate)."""
        with self._lock:
            return {"requests": self._probe_requests, "five_xx": self._probe_5xx}

    # -- measurement helpers (each wrapped so one bad source can't sink all) -

    def _memory_usage_percent(self) -> float:
        """Process RSS / system RAM * 100. Real, never faked.

        psutil sole authority (common.system_metrics); unavailable -> 0.0
        honestly rather than inventing a number.
        """
        try:
            from ..common.system_metrics import process_memory_percent

            return process_memory_percent()
        except Exception:
            return 0.0

    def _cpu_usage_percent(self) -> float:
        """Host CPU usage percent. Real, never faked.

        interval=None => % since the previous call; the 15s loop makes
        this a meaningful rolling average while staying non-blocking for
        the synchronous /v1/observability/metrics endpoint. psutil sole
        authority (common.system_metrics); unavailable -> 0.0.
        """
        try:
            from ..common.system_metrics import cpu_percent

            return cpu_percent()
        except Exception:
            return 0.0

    def _error_rate_percent(self) -> float:
        with self._lock:
            total = self._total_requests
            errs = self._count_5xx
        return (errs / max(1, total)) * 100.0

    def _latency_p99_ms(self) -> float:
        with self._lock:
            window = list(self._latencies)
        return percentile(window, 99, method="nearest") * 1000.0

    def _service_heartbeat_interval(self) -> float:
        # 判定归 heartbeat_value：篡改 _last_heartbeat inf/nan/容器
        # 曾使告警间隔 -inf/nan/崩；垃圾读 0 并重置基准自愈。
        from src.common.heartbeat_value import heartbeat_interval_seconds
        now = time.time()
        with self._lock:
            delta = heartbeat_interval_seconds(self._last_heartbeat, now)
            self._last_heartbeat = now
        return float(delta)

    def _audit_write_health(self) -> Dict[str, Any]:
        """Read-only write-health watermarks recorded by the audit store."""
        try:
            from ..kernels.audit import get_audit_write_health

            return get_audit_write_health()
        except Exception:
            # Cannot reach the audit module -> we cannot prove a lag, so report
            # "no lag" rather than inventing one. (A dead PROCESS is the
            # service-heartbeat rule's job; this metric is about the write path.)
            return {}

    def _audit_log_lag_seconds(self) -> float:
        """Age of the OLDEST audit-write request that has not landed yet.

        This measures write backlog, not event silence. An idle system issues no
        audit writes, so there is no backlog and the value is 0.0 -- it can run
        idle for ten minutes (or ten days) without firing. A genuine stall
        (writer blocked, DB write lock held by another process, disk wedged)
        leaves a real request uncommitted, and that request's age is the lag.

        A failed write ENDS its request; it is reported by
        ``audit_write_failing`` (failure streak, cleared only by a later
        successful write) rather than folded into this age.
        """
        return _mv.audit_health(self._audit_write_health())[0]

    def _audit_write_failing(self) -> float:
        """1.0 while an audit write has failed and no later write has succeeded.

        This is positive proof of a failed write plus absence of proof of
        recovery, so it stays 1.0 until a real successful append clears the
        streak. It is deliberately NOT time-based: a failure does not "age out".
        """
        return _mv.audit_health(self._audit_write_health())[1]

    # -- snapshot -----------------------------------------------------------

    def collect_snapshot(self) -> Dict[str, float]:
        """Compute the current value of all 7 metrics from real sources.

        Every key is always present (all have real emitters). Each helper is
        independently defended so one failing source yields 0.0 for that key
        instead of crashing the whole snapshot.
        """

        def _finite(fn) -> float:
            try:
                value = _mv.gauge_or_none(fn())
            except Exception:
                return 0.0
            return value if value is not None else 0.0

        return {
            "memory_usage_percent": _finite(self._memory_usage_percent),
            "cpu_usage_percent": _finite(self._cpu_usage_percent),
            "error_rate_percent": _finite(self._error_rate_percent),
            "latency_p99_ms": _finite(self._latency_p99_ms),
            "service_heartbeat_interval": _finite(
                self._service_heartbeat_interval),
            "audit_log_lag_seconds": _finite(self._audit_log_lag_seconds),
            "audit_write_failing": _finite(self._audit_write_failing),
        }


# Module-level singleton (mirrors the other *get_* accessors in this module).
_metric_collector: Optional["MetricCollector"] = None


def get_metric_collector() -> "MetricCollector":
    """Return the process-wide MetricCollector singleton."""
    global _metric_collector
    if _metric_collector is None:
        _metric_collector = MetricCollector()
    return _metric_collector


# Import 即接线（唯一权威 holder 在 http_latency）：exporter 第一次
# 抓取或后台预热，任一先 import 本模块，中间件随即开始喂 prometheus
# 家族与 collector。此前只在预热步接线，预热推迟到首屏后空闲窗后
# 计数失明 >=120s、404 告警永不 firing（run 51058227339 L5）。
_register_http_metrics_hooks(record_http_prometheus, get_metric_collector)
