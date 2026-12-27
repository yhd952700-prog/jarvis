"""JARVIS reliability & SRE observability scaffolding.

This package provides reliability signals that *complement* (never
replace) the existing ``src.observability`` Prometheus/OTel stack; tracing
delegates to that stack's OpenTelemetry authority (no second span
implementation here). It is
OBSERVATIONAL ONLY: it never mutates the audit record of record; chain-fork
healing is owned by U3 (chain-fork recovery framework — see
``docs/autonomous/UNKNOWN-TO-OWNER.md``).

Modules
-------
metrics         Counter / Gauge / Histogram API shell over prometheus_client (sole exposition authority).
audit_metrics   Audit-chain signals wired to ``src.kernels.audit`` public API (read-only).
structured_log  JSON structured-logging helpers (own namespace, non-intrusive).
tracing         TracingSpan API delegating to the OTel authority in src.observability.tracing
                (adapter keeps the duration histogram + structured logs only).

Hard boundary honoured: no subsystem here modifies kernel logic; every module
ships with tests, verification notes, docs (module docstrings), observability
(the metrics themselves), and recovery semantics (Evidence=missing is surfaced,
never swallowed).
"""
from __future__ import annotations

from .metrics import (
    Counter,
    Gauge,
    Histogram,
    ReliabilityMetric,
    MetricRegistry,
    REGISTRY,
    collect_prometheus_text,
    counter,
    gauge,
    get_metric_registry,
    histogram,
)
from .audit_metrics import (
    audit_evidence_status,
    audit_failure_total,
    audit_fork_count,
    audit_integrity_ok,
    audit_total_events,
    refresh_audit_metrics,
)
from .structured_log import StructuredLogger, get_struct_logger
from .tracing import TracingSpan, Tracer, get_tracer
from .checkpointer import (
    BackgroundVerifier,
    CheckpointStats,
    estimate_verify_seconds,
    get_background_verifier,
    start_background_verifier,
    stop_background_verifier,
)

__all__ = [
    "Counter",
    "Gauge",
    "Histogram",
    "ReliabilityMetric",
    "MetricRegistry",
    "REGISTRY",
    "collect_prometheus_text",
    "counter",
    "gauge",
    "get_metric_registry",
    "histogram",
    "audit_evidence_status",
    "audit_failure_total",
    "audit_fork_count",
    "audit_integrity_ok",
    "audit_total_events",
    "refresh_audit_metrics",
    "StructuredLogger",
    "get_struct_logger",
    "TracingSpan",
    "Tracer",
    "get_tracer",
    "BackgroundVerifier",
    "CheckpointStats",
    "estimate_verify_seconds",
    "get_background_verifier",
    "start_background_verifier",
    "stop_background_verifier",
]
