"""OpenTelemetry Collector status single exit (逐面换开源管道面).

选一: otel-collector from the 714 ledger winner list (补扫
1类, OTel 管道整面缺失). Face 9 gave the SDK half
(opentelemetry-api/sdk/exporter-otlp in src/observability/
tracing.py, env-gated OTLP endpoint); the receiving pipeline
was never given. Whole official usage = official contrib
image otel/opentelemetry-collector-contrib:0.167.0 pinned
(Apache-2.0, CNCF OpenTelemetry; core distro lacks the
health_check/debug components this POC uses, contrib is the
official full set). POC: scripts/otel_collector_poc.py on
the otel-collector-verify Actions runner (OTLP/HTTP receiver
+ debug exporter, real span POST, log assertion).

Boundary (honest, no fake green, no proven claim before the
workflow runs): the collector is not bundled, not wired as
the shipped exporter endpoint, and no telemetry backend is
connected; Actions POC terminal + production wiring
(endpoint config, auth, retention, log-signal privacy)
NOT_VERIFIED and owed. Shipped tracing authority stays
src/observability/tracing.py; zero self-built lines deleted.
This exit only reports status; nothing is executed here.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["otel_collector_status", "OTEL_COLLECTOR_IMAGE"]

OTEL_COLLECTOR_IMAGE = "otel/opentelemetry-collector-contrib:0.167.0@sha256:f563e1c93442c64c14b6922c9ec92ef611b74af509987e17014e685d64f2b8d0"


def otel_collector_status() -> dict[str, Any]:
    # PATH probe only; the collector itself is never executed.
    return path_tool_status(
        'OpenTelemetry Collector contrib', 'Apache-2.0',
        ('otelcol-contrib', 'otelcol'),
        'runs_otel_collector',
        'status only; Apache-2.0 whole official contrib image '
        '0.167.0 pinned, Actions POC prepared not yet run, '
        'not bundled, no backend connected, shipped tracing '
        'authority stays src/observability/tracing.py, '
        'zero self-built deleted, production wiring '
        'NOT_VERIFIED',
        pinned_version='0.167.0')
