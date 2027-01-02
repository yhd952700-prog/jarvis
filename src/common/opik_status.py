"""Opik status single exit (SBOM winner batch 25).

Opik (comet-ml/opik, Apache-2.0, Copyright (c) Comet ML,
Inc, wheel LICENSE verbatim; lock pin 2.5.16) is the sole
LLM-evaluation authority for local heuristic metrics only
(src/evaluation/llm_eval.py: Equals/Contains/
LevenshteinRatio/IsJson/RegexMatch, track=False, tracking/
analytics/Sentry hard-disabled before import, scores in the
single usage ledger, Space-scoped). No Opik server is
bundled or run and OpenTelemetry stays the sole tracing
authority -- no second tracing/evaluation authority.
Proven whole in the batch 25 Actions POC (official metrics
cross-checked against the whisper.cpp transcript). This
probe never imports opik; presence via find_spec, version
via package metadata only.
"""
from __future__ import annotations

import importlib.util
import sys


def opik_status() -> dict:
    if "opik" in sys.modules:
        installed = sys.modules["opik"] is not None
    else:
        try:
            installed = (
                importlib.util.find_spec("opik") is not None)
        except Exception:
            installed = False
    ver = None
    if installed:
        try:
            from importlib.metadata import version

            ver = version("opik")
        except Exception:
            ver = None
    return {
        "provider": "opik",
        "licence": "Apache-2.0",
        "pinned_version": "2.5.16",
        "installed": installed,
        "sdk_version": ver,
        "authority": "local heuristic metrics sole authority",
        "note": "status only; no server, no tracking, OTel "
                "stays sole tracing authority, not run here",
    }


__all__ = ["opik_status"]
