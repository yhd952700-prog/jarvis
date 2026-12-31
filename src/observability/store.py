"""
Observability Store for Jarvis AI OS

Provides:
- Span storage and retrieval
- Metric storage and aggregation
- Export to various formats (JSON, OTLP protobuf)
- Hash chain integrity for tamper evidence
"""

from pathlib import Path
import json
import threading
import time
from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)
from src.common.hash_chain import DEFAULT_HASH_ALG, HashChainStoreMixin
from typing import Dict, List, Optional, Any

from src.common import observability_value as _ov

from .models import Span, Metric

#: 同进程内多个 store 实例（以及多 worker 进程）的写入串行锁。
_PROCESS_WRITE_LOCK = threading.Lock()


class ObservabilityStore(HashChainStoreMixin):
    """
    Observability data store with integrity verification.

    Features:
    - JSON-based persistent storage
    - Hash chain for tamper evidence
    - Span and metric querying
    - Export capabilities
    """

    _hash_chain_records_attr = "_spans"

    def __init__(self, storage_path: str = "data/observability/spans.json"):
        if not isinstance(storage_path, (str, Path)) or not str(
                storage_path).strip():
            raise ValueError("observability storage_path must be text")
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._spans: Dict[str, Span] = {}
        self._metrics: Dict[str, Metric] = {}
        self._hash_chain: Optional[List[str]] = None
        self._hash_alg: str = DEFAULT_HASH_ALG
        self._load()

    def _load(self) -> None:
        """Load existing data from storage."""
        if self.storage_path.exists():
            try:
                data = json.loads(read_text_with_retry(self.storage_path))
                if not isinstance(data, dict):
                    raise ValueError("observability store must be an object")
                # One tampered row skips; it never wipes the store.
                self._spans = {}
                rows = data.get("spans")
                if isinstance(rows, dict):
                    for row in rows.values():
                        if isinstance(row, dict):
                            span = Span.from_dict(row)
                            self._spans[span.span_id] = span
                self._metrics = {}
                rows = data.get("metrics")
                if isinstance(rows, dict):
                    for row in rows.values():
                        if isinstance(row, dict):
                            metric = Metric.from_dict(row)
                            self._metrics[metric.name] = metric
                self._hash_chain = data.get("hash_chain")
                # P0-8c: NO default fallback. An envelope that declares
                # no algorithm is UNVERIFIED, never silently read as sha256.
                self._hash_alg = data.get("hash_alg")
                # Rebuild hash chain if missing or inconsistent
                if self._hash_alg and (
                    not self._hash_chain or len(self._hash_chain) != len(self._spans)
                ):
                    self._hash_chain = None
                    self._build_hash_chain()

            except Exception as e:
                print(f"Warning: Failed to load observability store: {e}")
                self._spans = {}
                self._metrics = {}
                self._hash_chain = None
        else:
            self._spans = {}
            self._metrics = {}
            self._hash_chain = None

    def _save(self) -> None:
        """Persist data to storage with hash chain.

        读-改-写事务：进程锁 → OS 文件锁 → 锁内重读磁盘 → 按 span/metric id
        合并（同 id 以内存为准，磁盘上其它进程刚写入的数据保留）→ 原子替换。
        合并后重建哈希链，避免"新 spans + 旧链"的错位。
        """
        path = str(self.storage_path)
        with _PROCESS_WRITE_LOCK:
            with exclusive_file_lock(f"{path}.lock", description="可观测性存储"):
                self._merge_disk_state()
                # Ensure hash chain is built
                if self._hash_alg:
                    self._build_hash_chain(persist=False)
                else:
                    # 没有声明算法就不伪造链：保持"未验证"语义。
                    self._hash_chain = None

                data = {
                    "version": 1,
                    "saved_at": time.time(),
                    "hash_alg": self._hash_alg,
                    "hash_chain": self._hash_chain,
                    "spans": {k: v.to_dict() for k, v in self._spans.items()},
                    "metrics": {k: v.to_dict() for k, v in self._metrics.items()},
                }
                # Temp file + fsync + os.replace: the old full rewrite truncated
                # the store first, so a crash mid-write lost every previously
                # recorded span.
                atomic_write_text(path, json.dumps(data, indent=2, allow_nan=False))

    def _merge_disk_state(self) -> None:
        """锁内重读磁盘；磁盘独有 span/metric 并回内存，同 id 以内存为准。"""
        if not self.storage_path.exists():
            return
        data = json.loads(read_text_with_retry(self.storage_path))
        if not isinstance(data, dict):
            raise ValueError(
                f"可观测性存储结构不合法（{self.storage_path}）：期望 JSON 对象"
            )
        rows = data.get("spans")
        if isinstance(rows, dict):
            for value in rows.values():
                if isinstance(value, dict):
                    span = Span.from_dict(value)
                    if span.span_id not in self._spans:
                        self._spans[span.span_id] = span
        rows = data.get("metrics")
        if isinstance(rows, dict):
            for value in rows.values():
                if isinstance(value, dict):
                    metric = Metric.from_dict(value)
                    if metric.name not in self._metrics:
                        self._metrics[metric.name] = metric

    # ==================== Span Operations ====================

    def emit_span(self, span: Span) -> str:
        """
        Emit (store) a span.

        Args:
            span: The span to store

        Returns:
            The span ID
        """
        if not isinstance(span, Span):
            raise TypeError("emit_span expects a Span")
        span = Span.from_dict(span.to_dict())  # re-judge mutations
        eid = span.span_id
        self._spans[eid] = span
        self._save()
        return eid

    def get_span(self, span_id: str) -> Optional[Span]:
        """Get a single span by ID."""
        judged = _ov.optional_id(span_id)
        return self._spans.get(judged) if judged else None

    def list_spans(self, filters: Optional[Dict[str, Any]] = None) -> List[Span]:
        """
        List spans with optional filters.

        Supported filter keys:
        - name
        - trace_id
        - parent_span_id
        - kind
        - start_time / end_time (timestamp range)
        - attributes (key-value pairs)
        """
        spans = list(self._spans.values())

        if filters is None:
            return spans
        if not isinstance(filters, dict):
            return []  # garbage filters never widen to everything
        if not filters:
            return spans

        result = []
        for span in spans:
            match = True
            for key, value in filters.items():
                # Handle nested attribute filters like "attributes.color"
                if key == "attributes":
                    if not isinstance(value, dict) or not isinstance(
                            span.attributes, dict):
                        match = False
                        break
                    for k, v in value.items():
                        # A missing attribute key is not a match.
                        if not isinstance(k, str) or \
                                span.attributes.get(k) != v:
                            match = False
                            break
                    if not match:
                        break
                elif hasattr(span, key):
                    span_val = getattr(span, key, None)
                    if span_val != value:
                        match = False
                        break
                else:
                    match = False
                    break
            if match:
                result.append(span)
        return result

    def filter_by_name(self, name: str) -> List[Span]:
        """Filter spans by name."""
        judged = _ov.model_name(name, None)  # type: ignore[arg-type]
        return [s for s in self._spans.values() if s.name == judged]

    def filter_by_trace_id(self, trace_id: str) -> List[Span]:
        """Filter spans by trace ID."""
        judged = _ov.optional_id(trace_id)
        return [s for s in self._spans.values()
                if judged and s.trace_id == judged]

    def filter_by_kind(self, kind: str) -> List[Span]:
        """Filter spans by kind."""
        judged = kind if isinstance(kind, str) and kind in _ov.SPAN_KINDS else None
        return [s for s in self._spans.values()
                if judged and s.kind == judged]

    def filter_by_parent(self, parent_span_id: str) -> List[Span]:
        """Filter spans by parent span ID."""
        judged = _ov.optional_id(parent_span_id)
        return [s for s in self._spans.values()
                if judged and s.parent_span_id == judged]

    def filter_by_time_range(self, start_time: int, end_time: int) -> List[Span]:
        """Filter spans by timestamp range."""
        start = _ov.timestamp_ns_or_none(start_time)
        end = _ov.timestamp_ns_or_none(end_time)
        if start is None or end is None:
            return []
        return [s for s in self._spans.values()
                if start <= (_ov.timestamp_ns_or_none(s.start_time) or 0)
                <= end]

    def filter_by_attribute(self, key: str, value: Any) -> List[Span]:
        """Filter spans by attribute value."""
        if not isinstance(key, str):
            return []
        return [s for s in self._spans.values()
                if isinstance(s.attributes, dict)
                and key in s.attributes
                and s.attributes.get(key) == value]

    # ==================== Metric Operations ====================

    def emit_metric(self, metric: Metric) -> str:
        """
        Emit (store) a metric.

        Args:
            metric: The metric to store

        Returns:
            The metric ID
        """
        if not isinstance(metric, Metric):
            raise TypeError("emit_metric expects a Metric")
        metric = Metric.from_dict(metric.to_dict())  # re-judge
        eid = metric.name
        self._metrics[eid] = metric
        self._save()
        return eid

    def get_metric(self, metric_name: str) -> Optional[Metric]:
        """Get a single metric by name."""
        judged = _ov.metric_name(metric_name)
        return self._metrics.get(judged) \
            if judged != "unknown" or metric_name == "unknown" else None

    def list_metrics(self) -> List[Metric]:
        """List all metrics."""
        return list(self._metrics.values())

    # ==================== Integrity ====================

    # ==================== Statistics ====================

    def get_stats(self) -> Dict[str, Any]:
        """Get observability store statistics."""
        span_count = len(self._spans)
        metric_count = len(self._metrics)

        # Count by kind
        kind_counts: Dict[str, int] = {}
        for span in self._spans.values():
            judged_kind = _ov.kind(span.kind)
            kind_counts[judged_kind] = kind_counts.get(judged_kind, 0) + 1

        # Count status
        status_counts: Dict[str, int] = {}
        for span in self._spans.values():
            judged_status = _ov.status(span.status)
            status_counts[judged_status] = status_counts.get(
                judged_status, 0) + 1

        return {
            "total_spans": span_count,
            "total_metrics": metric_count,
            "by_kind": kind_counts,
            "by_status": status_counts,
        }


# Module-level convenience functions
_default_store: Optional[ObservabilityStore] = None


def get_observability_store() -> ObservabilityStore:
    """Get the default observability store instance."""
    global _default_store
    if _default_store is None:
        _default_store = ObservabilityStore()
    return _default_store


def emit_span(span: Span) -> str:
    """Emit (store) a span using the default store."""
    return get_observability_store().emit_span(span)


def emit_metric(metric: Metric) -> str:
    """Emit (store) a metric using the default store."""
    return get_observability_store().emit_metric(metric)
