from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from ..brand import BRAND_LOCKUP
from ..common.csrf_value import csrf_write_rejected
from ..common.origin_value import same_origin_as_host
from ..common.server_value import (
    MAX_METRIC_BODY,
    legacy_host_allowed,
    metric_payload_or_none,
)
from .app import MetricsApplication

# Server-check 2026-12-28: this legacy standalone server is
# unauthenticated, so it is loopback-only with a CSRF write
# gate and no docs/openapi surface. Previously a cross-origin
# POST with a forged Host recorded metrics (DNS-rebinding /
# CSRF), /docs and /openapi.json were exposed, and the body
# accepted duplicate JSON keys, extra fields and unbounded
# provider text. Judgement: server_value (sole authority),
# Host parsing http_headers, CSRF csrf_value.
app = FastAPI(
    title=f"{BRAND_LOCKUP} Metrics API",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

metrics_app = MetricsApplication()

# 无鉴权事件 WebSocket（/ws/events）已删除（replace9）：事件出口
# 走产品网关的鉴权只读面 GET /v1/events，不再留无鉴权订阅全量
# 事件的坏先例。

_GUARDED_HEADERS = frozenset(
    {"host", "origin", "referer", "referrer", "sec-fetch-site"})


class _LegacyServerGuard:
    """Pure-ASGI Host + CSRF gate for the legacy server."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.inner(scope, receive, send)
            return
        headers: dict[str, str] = {}
        duplicate = False
        for raw_name, raw_value in scope.get("headers") or []:
            try:
                name = raw_name.decode("latin-1").lower()
                value = raw_value.decode("latin-1")
            except (AttributeError, UnicodeDecodeError):
                duplicate = True
                continue
            if name in _GUARDED_HEADERS:
                if name in headers:
                    duplicate = True
                headers.setdefault(name, value)
        raw_host = headers.get("host", "")
        if duplicate or not legacy_host_allowed(raw_host):
            await JSONResponse(
                {"detail": "host not allowed"}, status_code=400)(
                    scope, receive, send)
            return
        origin = headers.get("origin")
        if csrf_write_rejected(
                scope.get("method"), origin, headers.get("referer"),
                headers.get("sec-fetch-site"), raw_host,
                origin_allowlisted=bool(
                    origin and same_origin_as_host(origin, raw_host)),
                referrer=headers.get("referrer")):
            await JSONResponse(
                {"detail": "cross-site write rejected"},
                status_code=403)(scope, receive, send)
            return
        await self.inner(scope, receive, send)


app.add_middleware(_LegacyServerGuard)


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
async def add_metric(request: Request) -> dict:
    content_type = (request.headers.get("content-type") or "") \
        .split(";")[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(status_code=422, detail="invalid metric")
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_METRIC_BODY:
            raise HTTPException(status_code=422, detail="invalid metric")
    payload = metric_payload_or_none(body)
    if payload is None:
        raise HTTPException(status_code=422, detail="invalid metric")
    try:
        return metrics_app.record_metric(**payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
