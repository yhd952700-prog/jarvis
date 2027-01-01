"""OSS face 9 guard: observability -> OpenTelemetry whole official set.

The hand-written OTel-shaped span/metric models + JSON store
(src/observability/models.py, store.py) were a second authority with
zero production callers and are deleted. Span/metric truth lives
only in the official OTel API/SDK + OTLP exporter + FastAPI
instrumentation wired in src/observability/tracing.py.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_self_built_otel_clone_deleted():
    assert not (ROOT / "src/observability/models.py").exists()
    assert not (ROOT / "src/observability/store.py").exists()
    init = (ROOT / "src/observability/__init__.py").read_text(
        encoding="utf-8")
    for symbol in ("ObservabilityStore", "emit_span", "emit_metric",
                   "ScopeSpans", "ResourceMetrics"):
        assert symbol not in init, symbol


def test_official_otel_whole_set_declared_locked_sbom_notice():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    requirements = (ROOT / "requirements.txt").read_text(
        encoding="utf-8")
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    sbom = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    sbom_names = {c.get("name") for c in sbom.get("components", [])}
    for pkg in ("opentelemetry-api", "opentelemetry-sdk",
                "opentelemetry-exporter-otlp",
                "opentelemetry-instrumentation-fastapi"):
        assert pkg in pyproject, pkg
        assert pkg + "==" in requirements, pkg
        assert pkg in sbom_names, pkg
    assert "OpenTelemetry (Apache License 2.0" in notice
    assert "sole tracing authority" in notice


def test_official_usage_and_frontend_entry_wired():
    tracing = (ROOT / "src/observability/tracing.py").read_text(
        encoding="utf-8")
    for needle in ("TracerProvider", "MeterProvider",
                   "BatchSpanProcessor",
                   "PeriodicExportingMetricReader",
                   "FastAPIInstrumentor.instrument_app",
                   "OTEL_EXPORTER_OTLP_ENDPOINT"):
        assert needle in tracing, needle
    gateway = (ROOT / "src/gateway/observability.py").read_text(
        encoding="utf-8")
    assert "tracing_status" in gateway
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    assert "链路追踪" in island


def test_tracing_status_shape_no_endpoint_leak(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    from src.observability import tracing_status

    status = tracing_status()
    for key in ("available", "provider_configured",
                "endpoint_configured", "sdk_disabled"):
        assert isinstance(status[key], bool), key
    assert status["endpoint_configured"] is False
    assert "endpoint" not in status
