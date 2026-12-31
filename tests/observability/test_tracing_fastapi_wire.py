"""OTel SDK 真接线回归（2026-12-21 架构补强片 B）。

背景：pyproject 已声明 opentelemetry-api/sdk/exporter-otlp +
instrumentation-fastapi，tracing.py 已真挂 exporter + env 懒初始化，
但 FastAPIInstrumentor 全仓零调用、setup_tracing 无生产调用方——
HTTP 请求无 span，SDK 等于没真引入。本文件证：

- env 门：OTEL_EXPORTER_OTLP_ENDPOINT 未设 / OTEL_SDK_DISABLED 时
  不建 provider、不埋点（零出网零每请求开销）；
- 真接线：in-memory exporter 收到 HTTP 请求 server span（名/route/status）；
- 敏感头/凭证不入 span 属性（即使 capture-headers env 被设成敏感头）；
- 重复 instrument / 重复 setup_tracing / shutdown 幂等，关后可再接；
- gateway get_app 真调用 env 门接线（预置 in-memory provider 时复用）。
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.observability import tracing

pytestmark = pytest.mark.skipif(
    not tracing._OTEL_AVAILABLE,
    reason=f"opentelemetry 未真装包（降级环境）: {tracing._OTEL_IMPORT_ERROR}",
)

_CAPTURE_ENVS = (
    "OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST",
    "OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_RESPONSE",
    "OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SANITIZE_FIELDS",
)


@pytest.fixture(autouse=True)
def clean_tracing(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    monkeypatch.delenv("OTEL_SDK_DISABLED", raising=False)
    for name in _CAPTURE_ENVS:
        monkeypatch.delenv(name, raising=False)
    tracing.shutdown_tracing()
    yield
    tracing.shutdown_tracing()


def make_app() -> FastAPI:
    app = FastAPI()

    @app.get("/items/{item_id}")
    def get_item(item_id: int):
        return {"id": item_id}

    return app


def memory_exporter():
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    return InMemorySpanExporter()


def server_spans(exporter):
    from opentelemetry.trace import SpanKind

    return [s for s in exporter.get_finished_spans() if s.kind == SpanKind.SERVER]


def status_code(span):
    attrs = span.attributes or {}
    return attrs.get("http.status_code", attrs.get("http.response.status_code"))


def test_env_unset_no_provider_no_instrumentation():
    """端点未设：不建 provider、不埋点，请求照常（零出网零开销）。"""
    app = make_app()
    assert tracing.instrument_fastapi_app_from_env(app) is False
    assert tracing._tracer_provider is None
    assert tracing.tracing_status()["provider_configured"] is False
    assert not getattr(app, "_is_instrumented_by_opentelemetry", False)
    assert TestClient(app).get("/items/1").status_code == 200
    assert tracing._tracer_provider is None


def test_env_disabled_no_provider_no_instrumentation(monkeypatch):
    """端点已设但 OTEL_SDK_DISABLED：同样不建 provider、不埋点。"""
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:4317")
    monkeypatch.setenv("OTEL_SDK_DISABLED", "true")
    app = make_app()
    assert tracing.instrument_fastapi_app_from_env(app) is False
    assert tracing._tracer_provider is None
    assert not getattr(app, "_is_instrumented_by_opentelemetry", False)


def test_http_request_exports_server_span_with_route_and_status():
    """真接线：请求产生 server span，名/route/status/resource 齐全。"""
    exporter = memory_exporter()
    app = make_app()
    assert tracing.instrument_fastapi_app(app, span_exporter=exporter) is True

    assert TestClient(app).get("/items/42").status_code == 200

    spans = server_spans(exporter)
    assert len(spans) == 1
    span = spans[0]
    assert span.name == "GET /items/{item_id}"
    assert (span.attributes or {})["http.route"] == "/items/{item_id}"
    assert status_code(span) == 200
    assert span.resource.attributes["service.name"] == "jarvis-ai-os"


def test_env_endpoint_wires_real_otlp_provider(monkeypatch):
    """生产路：端点已设时 from_env 真建 provider 并埋点（导出异步，不等它）。"""
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:4317")
    app = make_app()
    assert tracing.instrument_fastapi_app_from_env(app) is True
    assert tracing._tracer_provider is not None
    assert getattr(app, "_is_instrumented_by_opentelemetry", False) is True
    assert TestClient(app).get("/items/3").status_code == 200
    assert tracing.tracing_status()["http_instrumented_apps"] == 1


def test_sensitive_headers_never_enter_span_attributes(monkeypatch):
    """capture-headers env 即使点名敏感头，span 属性也不得带头/凭证。"""
    monkeypatch.setenv(
        "OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST",
        "authorization,cookie,x-api-key,x-custom-secret",
    )
    monkeypatch.setenv(
        "OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_RESPONSE",
        "set-cookie",
    )
    exporter = memory_exporter()
    app = make_app()
    assert tracing.instrument_fastapi_app(app, span_exporter=exporter) is True

    resp = TestClient(app).get(
        "/items/9?token=QUERYSECRET",
        headers={
            "Authorization": "Bearer BEARERSECRET",
            "Cookie": "session=COOKIESECRET",
            "X-Api-Key": "APIKEYSECRET",
            "X-Custom-Secret": "CUSTOMSECRET",
        },
    )
    assert resp.status_code == 200

    spans = exporter.get_finished_spans()
    assert spans
    for span in spans:
        for key, value in (span.attributes or {}).items():
            assert "header" not in key.lower(), key
            text = str(value)
            for secret in (
                "BEARERSECRET",
                "COOKIESECRET",
                "APIKEYSECRET",
                "CUSTOMSECRET",
                "QUERYSECRET",
            ):
                assert secret not in text, (key, secret)


def test_repeat_instrument_and_setup_idempotent(monkeypatch):
    """重复 instrument 不叠中间件（每请求恰一 span）；重复 setup 换新
    exporter 后 span 跟到新 provider，不丢进已 shutdown 的旧 provider。"""
    exporter = memory_exporter()
    app = make_app()
    assert tracing.instrument_fastapi_app(app, span_exporter=exporter) is True
    assert tracing.instrument_fastapi_app(app, span_exporter=exporter) is True
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:4317")
    assert tracing.instrument_fastapi_app_from_env(app) is True

    assert TestClient(app).get("/items/1").status_code == 200
    assert len(server_spans(exporter)) == 1

    exporter2 = memory_exporter()
    tracing.setup_tracing(service_name="jarvis-test", span_exporter=exporter2)
    assert TestClient(app).get("/items/2").status_code == 200
    assert len(server_spans(exporter)) == 1
    assert len(server_spans(exporter2)) == 1


def test_shutdown_uninstruments_and_rewire_works():
    """shutdown 幂等且摘埋点（关后请求无 span）；之后可重新接线。"""
    exporter = memory_exporter()
    app = make_app()
    assert tracing.instrument_fastapi_app(app, span_exporter=exporter) is True
    client = TestClient(app)
    assert client.get("/items/1").status_code == 200
    assert len(server_spans(exporter)) == 1

    tracing.shutdown_tracing()
    tracing.shutdown_tracing()
    assert tracing._tracer_provider is None
    assert not getattr(app, "_is_instrumented_by_opentelemetry", False)
    assert client.get("/items/2").status_code == 200
    assert len(server_spans(exporter)) == 1

    exporter2 = memory_exporter()
    assert tracing.instrument_fastapi_app(app, span_exporter=exporter2) is True
    assert client.get("/items/3").status_code == 200
    assert len(server_spans(exporter2)) == 1


def test_gateway_get_app_wires_http_tracing_from_env(monkeypatch):
    """gateway 生产接线：端点已设时 get_app() 真埋点，请求出 span。

    预置 in-memory provider 后 from_env 复用它（不另建 OTLP provider），
    故本测不出网；span route 证明埋的是 gateway 自己的 app。
    """
    exporter = memory_exporter()
    tracing.setup_tracing(service_name="jarvis-test", span_exporter=exporter)
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:4317")

    from src.gateway.main import get_app

    app = get_app()
    assert getattr(app, "_is_instrumented_by_opentelemetry", False) is True
    TestClient(app, raise_server_exceptions=False).get("/v1/health")

    spans = [s for s in server_spans(exporter)
             if (s.attributes or {}).get("http.route") == "/v1/health"]
    assert len(spans) == 1
    assert status_code(spans[0]) is not None
