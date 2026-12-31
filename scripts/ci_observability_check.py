#!/usr/bin/env python3
"""CI Observability Check Script.

Validates the authoritative observability implementation in
``src/observability/`` (OpenTelemetry tracing wrapper + Prometheus
metrics exposition).

History: this script used to exercise the legacy, never-wired
``src/adapters/observability/`` package (Langfuse/Phoenix export
wrappers on a removed SDK API). That package and the langfuse
dependency were deleted on 2026-12-17 (P0-2): Langfuse remains a
candidate only (see oss-registry.yaml), pending a deployment-form
decision. Do not re-point this check at a candidate backend.

Exit codes: 0 = every check ran and the OTel wrapper is available;
1 = a check really failed; 3 = NOT VERIFIED (the OTel wrapper
degraded to its no-op path, so real tracing was not exercised --
a graceful fallback is not evidence, never a green pass).
"""

import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    print("=" * 60)
    print("Jarvis - CI Observability Validation (src/observability)")
    print("=" * 60)

    # 1. Legacy dead adapter must stay deleted.
    print("\n1. Checking legacy adapter package is absent...")
    legacy = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "src", "adapters", "observability",
    )
    if os.path.exists(legacy):
        print("   FAIL src/adapters/observability exists again (deleted 2026-12-17 P0-2)")
        return 1
    print("   OK src/adapters/observability absent")

    # 2. Authoritative tracing surface: span create/end contract.
    print("\n2. Testing src.observability.tracing span contract...")
    try:
        from src.observability import tracing

        ctx = tracing.create_span("ci.observability.validation")
        with ctx as span:
            setter = getattr(span, "set_attribute", None)
            if callable(setter):
                setter("ci.check", True)
        tracing.end_span(tracing.create_span("ci.observability.end"))
        tracer = tracing.get_tracer("ci-observability-check")
        assert tracer is not None
        print("   OK create_span/end_span/get_tracer contract holds")
    except Exception as e:
        print(f"   FAIL tracing contract failed: {e}")
        return 1

    # 3. Prometheus metrics exposition.
    print("\n3. Testing src.observability.metrics exposition...")
    try:
        from src.observability.metrics import generate_metrics

        output = generate_metrics()
        assert isinstance(output, (bytes, bytearray)) and len(output) > 100, (
            f"generate_metrics() returned {len(output)} bytes"
        )
        print(f"   OK generate_metrics() returned {len(output)} bytes")
    except Exception as e:
        print(f"   FAIL generate_metrics() failed: {e}")
        return 1

    # 4. Summary -- a no-op degradation is NOT a pass.
    print("\n" + "=" * 60)
    if not tracing._OTEL_AVAILABLE:
        print(
            "CI Observability Validation: NOT VERIFIED -- OpenTelemetry "
            "wrapper degraded to no-op (%s); real tracing was NOT exercised."
            % getattr(tracing, "_OTEL_IMPORT_ERROR", "unknown import error")
        )
        print("=" * 60)
        return 3
    print("CI Observability Validation: ALL CHECKS PASSED OK")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
