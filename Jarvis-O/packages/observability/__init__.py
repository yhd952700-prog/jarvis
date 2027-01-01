"""observability — 十源 packages 层 facade.

指标 / 追踪：OpenTelemetry 官方整套为唯一权威
（src.observability.tracing）；自研 span/metric 模型与 JSON
store 已于 OSS 面 9 删除，不再导出第二权威。
"""

from src.observability.metrics import (
    track_agent_task,
    track_coordination,
)
from src.observability.tracing import (
    create_span,
    end_span,
    tracing_status,
    track_ai_operation,
)

__all__ = [
    "track_agent_task",
    "track_coordination",
    "create_span",
    "end_span",
    "track_ai_operation",
    "tracing_status",
]
