"""Observability Models for Jarvis AI OS

Shapes are judged by ``src.common.observability_value`` (sole
authority): garbage ids/names/kinds/statuses/timestamps/attributes
never ride into a span, metric or the store file, sensitive
attribute values are redacted, and ``from_dict`` on a non-dict or
tampered row reads a judged default instead of crashing.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime

from src.common import observability_value as _ov


def _now_ns() -> int:
    return int(datetime.now().timestamp() * 1e9)


class SpanKind:
    """Span kind enumeration."""
    UNKNOWN = "unknown"
    INTERNAL = "internal"
    SERVER = "server"
    CLIENT = "client"
    PRODUCER = "producer"
    CONSUMER = "consumer"


class Status:
    """Span status values."""
    UNKNOWN = "unspecified"
    OK = "ok"
    ERROR = "error"
    CANCELLED = "cancelled"


class SeverityNumber:
    """Severity number for attributes."""
    TRACE = 1
    DEBUG = 2
    INFO = 3
    WARNING = 4
    ERROR = 5
    FATAL = 6


@dataclass
class AttributeValue:
    """Generic attribute value for span attributes."""
    value: Any
    type_: str = "string"

    STRING = "string"
    INT = "int"
    BOOL = "bool"
    DBL = "dbl"
    STRING_ARRAY = "string_array"
    INT_ARRAY = "int_array"
    DBL_ARRAY = "dbl_array"
    BOOL_ARRAY = "bool_array"

    def __post_init__(self):
        self.type_ = _ov.attribute_type(self.type_)
        judged = _ov.attributes({"value": self.value})
        self.value = judged.get("value")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {f"value.{_ov.attribute_type(self.type_)}": self.value}


@dataclass
class SpanContext:
    """Context carrying span identification information."""
    trace_id: str
    span_id: str
    trace_flags: int = 0x01  # DEFAULT
    trace_state: Optional[str] = None

    def __post_init__(self):
        self.trace_id = _ov.span_id(self.trace_id)
        self.span_id = _ov.span_id(self.span_id)
        self.trace_flags = _ov.trace_flags(self.trace_flags)
        self.trace_state = _ov.trace_state_or_none(self.trace_state)


@dataclass
class Span:
    """Core data model for a distributed trace span."""
    span_id: str
    trace_id: str
    name: str
    kind: str = SpanKind.INTERNAL
    start_time: Optional[int] = None
    end_time: Optional[int] = None
    attributes: Dict[str, Any] = field(default_factory=dict)
    status: str = Status.UNKNOWN
    parent_span_id: Optional[str] = None
    trace_state: Optional[str] = None
    dropped_attributes_count: int = 0

    def __post_init__(self):
        self.span_id = _ov.span_id(self.span_id)
        self.trace_id = _ov.span_id(self.trace_id)
        self.name = _ov.model_name(self.name)
        self.kind = _ov.kind(self.kind)
        self.start_time = _ov.timestamp_ns_or_none(self.start_time)
        self.end_time = _ov.timestamp_ns_or_none(self.end_time)
        if self.start_time is None:
            self.start_time = _now_ns()
        if self.end_time is None:
            self.end_time = _now_ns()
        self.attributes = _ov.attributes(self.attributes)
        self.status = _ov.status(self.status)
        self.parent_span_id = _ov.optional_id(self.parent_span_id)
        self.trace_state = _ov.trace_state_or_none(self.trace_state)
        self.dropped_attributes_count = _ov.dropped_count(
            self.dropped_attributes_count)

    def set_attribute(self, key: str, value: Any) -> None:
        """Set a span attribute (judged; garbage is a no-op)."""
        if not isinstance(self.attributes, dict):
            self.attributes = {}
        judged = _ov.attributes({key: value}) \
            if isinstance(key, str) else {}
        self.attributes.update(judged)

    def get_attribute(self, key: str, default: Any = None) -> Any:
        """Get a span attribute."""
        if not isinstance(key, str) or not isinstance(
                self.attributes, dict):
            return default
        return self.attributes.get(key, default)

    def to_dict(self) -> Dict[str, Any]:
        """Convert span to dictionary for serialization."""
        # Re-judge: fields mutated after construction must not ride.
        return {
            "span_id": _ov.span_id(self.span_id),
            "trace_id": _ov.span_id(self.trace_id),
            "name": _ov.model_name(self.name),
            "kind": _ov.kind(self.kind),
            "start_time": _ov.timestamp_ns_or_none(self.start_time),
            "end_time": _ov.timestamp_ns_or_none(self.end_time),
            "attributes": _ov.attributes(self.attributes),
            "status": _ov.status(self.status),
            "parent_span_id": _ov.optional_id(self.parent_span_id),
            "trace_state": _ov.trace_state_or_none(self.trace_state),
            "dropped_attributes_count": _ov.dropped_count(
                self.dropped_attributes_count),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Span":
        """Create Span from dictionary (non-dict reads defaults)."""
        if not isinstance(data, dict):
            data = {}
        return cls(
            span_id=data.get("span_id"),
            trace_id=data.get("trace_id"),
            name=data.get("name", ""),
            kind=data.get("kind", SpanKind.INTERNAL),
            start_time=data.get("start_time"),
            end_time=data.get("end_time"),
            attributes=data.get("attributes", {}),
            status=data.get("status", Status.UNKNOWN),
            parent_span_id=data.get("parent_span_id"),
            trace_state=data.get("trace_state"),
            dropped_attributes_count=data.get(
                "dropped_attributes_count", 0),
        )


@dataclass
class ObservabilityEvent:
    """An event within a span."""
    name: str
    time: Optional[int] = None
    attributes: Dict[str, Any] = field(default_factory=dict)
    dropped_attributes_count: int = 0

    def __post_init__(self):
        self.name = _ov.model_name(self.name)
        self.time = _ov.timestamp_ns_or_none(self.time)
        self.attributes = _ov.attributes(self.attributes)
        self.dropped_attributes_count = _ov.dropped_count(
            self.dropped_attributes_count)

    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "name": _ov.model_name(self.name),
            "time": _ov.timestamp_ns_or_none(self.time),
            "attributes": _ov.attributes(self.attributes),
            "dropped_attributes_count": _ov.dropped_count(
                self.dropped_attributes_count),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ObservabilityEvent":
        """Create ObservabilityEvent from dictionary."""
        if not isinstance(data, dict):
            data = {}
        return cls(
            name=data.get("name", ""),
            time=data.get("time"),
            attributes=data.get("attributes", {}),
            dropped_attributes_count=data.get(
                "dropped_attributes_count", 0),
        )


@dataclass
class Link:
    """A link from another span."""
    span_id: str
    trace_id: str
    kind: str = SpanKind.INTERNAL
    attributes: Dict[str, Any] = field(default_factory=dict)
    dropped_attributes_count: int = 0

    def __post_init__(self):
        self.span_id = _ov.span_id(self.span_id)
        self.trace_id = _ov.span_id(self.trace_id)
        self.kind = _ov.kind(self.kind)
        self.attributes = _ov.attributes(self.attributes)
        self.dropped_attributes_count = _ov.dropped_count(
            self.dropped_attributes_count)

    def to_dict(self) -> Dict[str, Any]:
        """Convert link to dictionary."""
        return {
            "span_id": _ov.span_id(self.span_id),
            "trace_id": _ov.span_id(self.trace_id),
            "kind": _ov.kind(self.kind),
            "attributes": _ov.attributes(self.attributes),
            "dropped_attributes_count": _ov.dropped_count(
                self.dropped_attributes_count),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Link":
        """Create Link from dictionary."""
        if not isinstance(data, dict):
            data = {}
        return cls(
            span_id=data.get("span_id", ""),
            trace_id=data.get("trace_id", ""),
            kind=data.get("kind", SpanKind.INTERNAL),
            attributes=data.get("attributes", {}),
            dropped_attributes_count=data.get(
                "dropped_attributes_count", 0),
        )


@dataclass
class Resource:
    """Resource information for the span."""
    attributes: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.attributes = _ov.attributes(self.attributes)
        if not self.attributes:
            self.attributes = {
                "service.name": "jarvis-ai-os",
                "service.version": "1.0.0",
            }


@dataclass
class InstrumentationScope:
    """Instrumentation scope information."""
    name: str
    version: Optional[str] = None

    def __post_init__(self):
        self.name = _ov.model_name(self.name, "unknown")
        self.version = _ov.trace_state_or_none(self.version)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": _ov.model_name(self.name, "unknown"),
            "version": _ov.trace_state_or_none(self.version),
        }


@dataclass
class ScopeSpans:
    """Spans from a single instrumentation scope."""
    scope: InstrumentationScope
    spans: List[Span] = field(default_factory=list)

    def __post_init__(self):
        if not isinstance(self.scope, InstrumentationScope):
            self.scope = InstrumentationScope(name="unknown")
        if not isinstance(self.spans, list):
            self.spans = []
        self.spans = [s for s in self.spans if isinstance(s, Span)]

    def add(self, span: Span) -> None:
        """Add a span (non-Span garbage is ignored)."""
        if isinstance(span, Span):
            if not isinstance(self.spans, list):
                self.spans = []
            self.spans.append(span)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        scope = self.scope if isinstance(
            self.scope, InstrumentationScope) else \
            InstrumentationScope(name="unknown")
        spans = self.spans if isinstance(self.spans, list) else []
        return {
            "scope": scope.to_dict(),
            "spans": [s.to_dict() for s in spans
                      if isinstance(s, Span)],
        }


@dataclass
class MetricPoint:
    """A single metric data point."""
    timestamp: int
    value: float
    attributes: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        judged_ts = _ov.timestamp_ns_or_none(self.timestamp)
        self.timestamp = judged_ts if judged_ts is not None else _now_ns()
        judged_value = _ov.point_value_or_none(self.value)
        self.value = judged_value if judged_value is not None else 0.0
        self.attributes = _ov.attributes(self.attributes)


def _judged_points(points: Any) -> List[MetricPoint]:
    if not isinstance(points, list):
        return []
    out: List[MetricPoint] = []
    for point in points[-_ov.MAX_POINTS:]:
        if isinstance(point, MetricPoint):
            value = _ov.point_value_or_none(point.value)
            if value is None:
                continue
            out.append(MetricPoint(
                timestamp=point.timestamp, value=value,
                attributes=point.attributes))
        elif isinstance(point, dict):
            value = _ov.point_value_or_none(point.get("value"))
            if value is None:
                continue
            out.append(MetricPoint(
                timestamp=point.get("timestamp"), value=value,
                attributes=point.get("attributes", {})))
    return out


@dataclass
class Metric:
    """A metric observation."""
    name: str
    description: str = ""
    unit: str = ""
    kind: str = "gauge"  # gauge, counter, histogram, summary
    aggregation_temporality: str = "delta"
    metric_type: str = "double"
    double_data_points: List[MetricPoint] = field(default_factory=list)
    int_data_points: List[MetricPoint] = field(default_factory=list)
    explicit_histogram: Optional[Any] = None

    def __post_init__(self):
        self.name = _ov.metric_name(self.name)
        self.description = _ov.metric_text(self.description)
        self.unit = _ov.metric_text(self.unit)
        self.kind = _ov.metric_kind(self.kind)
        self.aggregation_temporality = _ov.temporality(
            self.aggregation_temporality)
        self.metric_type = _ov.metric_type(self.metric_type)
        self.double_data_points = _judged_points(self.double_data_points)
        self.int_data_points = _judged_points(self.int_data_points)

    def add_observation(self, value: float,
                        attributes: Optional[Dict[str, Any]] = None
                        ) -> None:
        """Add a metric observation (garbage value is skipped)."""
        judged = _ov.point_value_or_none(value)
        if judged is None:
            return
        point = MetricPoint(
            timestamp=_now_ns(),
            value=judged,
            attributes=attributes if isinstance(attributes, dict) else {},
        )
        target = self.double_data_points \
            if _ov.metric_type(self.metric_type) == "double" \
            else self.int_data_points
        if not isinstance(target, list):
            target = []
            if _ov.metric_type(self.metric_type) == "double":
                self.double_data_points = target
            else:
                self.int_data_points = target
        target.append(point)
        del target[:-_ov.MAX_POINTS]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": _ov.metric_name(self.name),
            "description": _ov.metric_text(self.description),
            "unit": _ov.metric_text(self.unit),
            "kind": _ov.metric_kind(self.kind),
            "aggregation_temporality": _ov.temporality(
                self.aggregation_temporality),
            "metric_type": _ov.metric_type(self.metric_type),
            "double_data_points": [
                {"timestamp": p.timestamp, "value": p.value,
                 "attributes": p.attributes}
                for p in _judged_points(self.double_data_points)
            ],
            "int_data_points": [
                {"timestamp": p.timestamp, "value": p.value,
                 "attributes": p.attributes}
                for p in _judged_points(self.int_data_points)
            ],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Metric":
        """Create Metric from dictionary (non-dict reads defaults).

        This was missing while the store called it: any store file
        holding a metric failed to load and lost every span too.
        """
        if not isinstance(data, dict):
            data = {}
        return cls(
            name=data.get("name", "unknown"),
            description=data.get("description", ""),
            unit=data.get("unit", ""),
            kind=data.get("kind", "gauge"),
            aggregation_temporality=data.get(
                "aggregation_temporality", "delta"),
            metric_type=data.get("metric_type", "double"),
            double_data_points=data.get("double_data_points", []),
            int_data_points=data.get("int_data_points", []),
        )


@dataclass
class ResourceMetrics:
    """Resource-level metrics."""
    resource: Resource
    scopes: List[Any] = field(default_factory=list)

    def __post_init__(self):
        if not isinstance(self.resource, Resource):
            self.resource = Resource()
        if not isinstance(self.scopes, list):
            self.scopes = []

    def add_scope(self, scope: Any) -> None:
        """Add instrumentation scope."""
        if not isinstance(self.scopes, list):
            self.scopes = []
        self.scopes.append(scope)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        resource = self.resource if isinstance(self.resource, Resource) \
            else Resource()
        scopes = self.scopes if isinstance(self.scopes, list) else []
        return {
            "resource": {
                "attributes": _ov.attributes(resource.attributes),
            },
            "scope_metrics": [
                s.to_dict() for s in scopes
                if callable(getattr(s, "to_dict", None))
            ],
        }
