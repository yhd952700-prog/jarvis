from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from ..brand import BRAND_LOCKUP
from .app import MetricsApplication

app = FastAPI(title=f"{BRAND_LOCKUP} Metrics API", version="0.1.0")

metrics_app = MetricsApplication()

# 无鉴权事件 WebSocket（/ws/events）已删除（replace9）：事件出口
# 走产品网关的鉴权只读面 GET /v1/events，不再留无鉴权订阅全量
# 事件的坏先例。


class ProviderMetricIn(BaseModel):
    provider: str
    model: str
    latency_ms: float = Field(ge=0)
    success_rate: float = Field(ge=0, le=1)


@app.get("/health")
def health() -> dict:
    return metrics_app.health()


@app.get("/ready")
def ready() -> dict:
    return metrics_app.ready()


@app.get("/metrics")
def list_metrics(limit: int = 10) -> dict:
    return metrics_app.list_metrics(limit=limit)


@app.post("/metrics/provider")
def add_metric(payload: ProviderMetricIn) -> dict:
    try:
        return metrics_app.record_metric(
            provider=payload.provider,
            model=payload.model,
            latency_ms=payload.latency_ms,
            success_rate=payload.success_rate,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
