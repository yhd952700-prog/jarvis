"""Reliability metric primitives —— prometheus_client 唯一权威。

2026-12-19 全球扩展第十八批分片 A：此前本模块手写第二套 Prometheus
exposition（Counter/Gauge/Histogram 存储 + ``_prom_lines`` 拼文本），与
``src.observability.metrics`` 的 prometheus_client 双权威。探针实测旧面
缺陷：HELP 描述换行可注入伪造指标行、``9abc``/中文非法指标名照收、
Counter ``inc(NaN)`` 永久污染且暴露 ``nan``、Counter ``set`` 可减小违
单调、Gauge ``inf``/``nan`` 暴露非法格式、Histogram 乱序/NaN 桶照收、
空桶静默回落默认桶。

现存储/累计/桶计数/暴露格式（HELP 转义、``*_created`` 样本、浮点格式）
全委托 prometheus_client（已直接声明 ``prometheus-client>=0.19.0``、锁
0.26.0、Apache-2.0，oss-registry used:yes）；本模块只保留既有 API 外壳
与 fail-closed 门：非法指标名、非有限/负增量、非数值、乱序桶一律
``ValueError``，绝不靠库的静默改名或 NaN 累计蒙混。真实指标名样本不变
（``*_total`` counter / gauge / histogram），counter 另有标准
``*_created`` 样本；无 ``_total`` 后缀的 counter 样本名按库惯例补
``_total``。Counter ``set`` 只许单调推进（绝对值同步），减小 fail-closed。

prometheus_client 延迟导入（导入期构造 PlatformCollector，Windows 上
0.5–1.1s，见 gateway/main 同口径）：只导入本模块不付成本，首次建指标
才导入；它是运行期直接声明依赖，缺失即 ImportError 大声失败，不回落
第二套手写实现。

指标仍是 OBSERVATIONAL only：不改审计记录之记录；fork healing 归 U3。
缺失/崩溃的权威存储报 ``audit_evidence_status = 0``，不静默吞。
"""
from __future__ import annotations

import re
import threading
from typing import Dict, List, Optional, Tuple

from src.common import counter_value as _cv
from src.common import gauge_value as _gv

_DEFAULT_BUCKETS = (0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
_NAME_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")

_prom = None
_prom_lock = threading.Lock()


def _prometheus():
    """延迟导入 prometheus_client 唯一权威（幂等、线程安全）。"""
    global _prom
    if _prom is None:
        with _prom_lock:
            if _prom is None:
                import prometheus_client

                _prom = prometheus_client
    return _prom


def _finite_number(value, what: str) -> float:
    # gauge_value sole authority; garbage never repr()-ed (secret riding).
    return _gv.finite_number(value, what)


class ReliabilityMetric:
    """既有 API 外壳基类；真指标对象在 ``self._metric``（prometheus_client）。"""

    _TYPE = "untyped"

    def __init__(self, name: str, description: str = "", unit: str = "") -> None:
        if not isinstance(name, str) or not _NAME_RE.match(name):
            raise ValueError("invalid metric name")
        if not isinstance(description, str) or not isinstance(unit, str):
            raise ValueError("metric description/unit must be str")
        if any(0xD800 <= ord(ch) <= 0xDFFF
               for ch in description + unit):
            raise ValueError("metric description/unit must be encodable")
        self.name = name
        self.description = description
        self.unit = unit
        prom = _prometheus()
        self._registry = prom.CollectorRegistry()
        self._metric = self._build(prom)

    def _build(self, prom):  # pragma: no cover - 子类实现
        raise NotImplementedError

    def _sample_named(self, sample_name: str) -> float:
        for family in self._registry.collect():
            for sample in family.samples:
                if sample.name == sample_name:
                    return float(sample.value)
        raise KeyError(sample_name)  # pragma: no cover - 库恒产出该样本

    def sample(self) -> float:
        raise NotImplementedError

    @property
    def _value(self) -> float:
        """既有读面兼容（checkpointer 测试直读 gauge 当前值）。"""
        return self.sample()

    def _prom_lines(self) -> List[str]:
        text = _prometheus().generate_latest(self._registry).decode("utf-8")
        return text.splitlines()


class Counter(ReliabilityMetric):
    """Monotonic counter（只增；set 只许单调绝对值同步）。"""

    _TYPE = "counter"

    def _build(self, prom):
        return prom.Counter(
            self.name, self.description or self.name, registry=self._registry
        )

    def inc(self, amount: float = 1.0) -> None:
        number = _cv.increment(amount)
        _cv.stepped(self.sample(), number)
        metric = getattr(self, "_metric", None)
        if not callable(getattr(metric, "inc", None)):
            raise ValueError("counter metric unavailable")
        metric.inc(number)

    def set(self, value: float) -> None:
        number = _finite_number(value, "counter value")
        if number < 0:
            raise ValueError("counter cannot be negative")
        current = self.sample()
        if number < current:
            raise ValueError("counter cannot decrease")
        if number > current:
            metric = getattr(self, "_metric", None)
            if not callable(getattr(metric, "inc", None)):
                raise ValueError("counter metric unavailable")
            metric.inc(number - current)

    def sample(self) -> float:
        if not isinstance(self.name, str) or not _NAME_RE.match(self.name):
            raise ValueError("invalid metric name")
        sample_name = self.name if self.name.endswith("_total") else f"{self.name}_total"
        return self._sample_named(sample_name)


class Gauge(ReliabilityMetric):
    """Gauge（可增可减；非有限值 fail-closed 不污染）。"""

    _TYPE = "gauge"

    def _build(self, prom):
        return prom.Gauge(
            self.name, self.description or self.name, registry=self._registry
        )

    def set(self, value: float) -> None:
        self._metric.set(_finite_number(value, "gauge value"))

    def inc(self, amount: float = 1.0) -> None:
        step = _gv.delta(amount, "gauge increment")
        _gv.stepped(self.sample(), step, 1, "gauge increment")
        self._metric.inc(step)

    def dec(self, amount: float = 1.0) -> None:
        step = _gv.delta(amount, "gauge decrement")
        _gv.stepped(self.sample(), step, -1, "gauge decrement")
        self._metric.dec(step)

    def sample(self) -> float:
        return self._sample_named(self.name)


class Histogram(ReliabilityMetric):
    """Histogram（桶计数/累计/暴露全归 prometheus_client）。"""

    _TYPE = "histogram"

    def __init__(
        self,
        name: str,
        description: str = "",
        unit: str = "",
        buckets: Optional[Tuple[float, ...]] = None,
    ) -> None:
        if buckets is None:
            checked = _DEFAULT_BUCKETS
        elif isinstance(buckets, (list, tuple)):
            checked = tuple(_finite_number(b, "histogram bucket") for b in buckets)
            if not checked:
                raise ValueError("histogram buckets must not be empty")
            if any(b <= a for a, b in zip(checked, checked[1:])):
                raise ValueError("histogram buckets must be strictly increasing")
        else:
            raise ValueError("histogram buckets must be a list/tuple")
        self._buckets = checked
        super().__init__(name, description, unit)

    def _build(self, prom):
        return prom.Histogram(
            self.name,
            self.description or self.name,
            buckets=list(self._buckets),
            registry=self._registry,
        )

    def observe(self, value: float) -> None:
        self._metric.observe(_finite_number(value, "histogram observation"))

    def sample(self) -> float:
        return self._sample_named(f"{self.name}_sum")


class MetricRegistry:
    """Thread-safe registry of named metrics（去重/类型冲突语义不变）。"""

    def __init__(self) -> None:
        self._metrics: Dict[str, ReliabilityMetric] = {}
        self._lock = threading.Lock()

    def register(self, metric: ReliabilityMetric) -> ReliabilityMetric:
        if not isinstance(metric, ReliabilityMetric) \
                or not isinstance(metric.name, str) \
                or not _NAME_RE.match(metric.name):
            raise TypeError("metric must be a ReliabilityMetric")
        with self._lock:
            if not isinstance(self._metrics, dict):
                self._metrics = {}
            existing = self._metrics.get(metric.name)
            if existing is not None:
                if not isinstance(existing, type(metric)):
                    raise TypeError(
                        f"metric {metric.name!r} already registered as "
                        f"{type(existing).__name__}"
                    )
                return existing
            self._metrics[metric.name] = metric
            return metric

    def get(self, name: str) -> Optional[ReliabilityMetric]:
        if not isinstance(name, str):
            return None
        with self._lock:
            return self._metrics.get(name) if isinstance(self._metrics, dict) else None

    def collect_text(self) -> str:
        with self._lock:
            store = self._metrics if isinstance(self._metrics, dict) else {}
            metrics = [store[name] for name in sorted(
                k for k in store if isinstance(k, str))
                if isinstance(store[name], ReliabilityMetric)]
        prom = _prometheus()
        parts = [
            prom.generate_latest(metric._registry).decode("utf-8")
            for metric in metrics
        ]
        return "\n".join(parts)


REGISTRY = MetricRegistry()


def get_metric_registry() -> MetricRegistry:
    return REGISTRY


def _get_or_create(metric_cls, name, description, unit, **extra):
    existing = REGISTRY.get(name)
    if existing is not None:
        if not isinstance(existing, metric_cls):
            raise TypeError(
                f"metric {name!r} already registered as {type(existing).__name__}"
            )
        return existing
    return REGISTRY.register(metric_cls(name, description, unit, **extra))


def counter(name: str, description: str = "", unit: str = "") -> Counter:
    return _get_or_create(Counter, name, description, unit)


def gauge(name: str, description: str = "", unit: str = "") -> Gauge:
    return _get_or_create(Gauge, name, description, unit)


def histogram(
    name: str,
    description: str = "",
    unit: str = "",
    buckets: Optional[Tuple[float, ...]] = None,
) -> Histogram:
    return _get_or_create(Histogram, name, description, unit, buckets=buckets)


def collect_prometheus_text(registry: Optional[MetricRegistry] = None) -> str:
    if registry is not None and not isinstance(registry, MetricRegistry):
        raise TypeError("registry must be a MetricRegistry")
    return (registry or REGISTRY).collect_text()
