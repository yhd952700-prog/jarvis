"""Trail-check residual guards (docs/TRAIL-CHECK-20261226.md 续批)."""
from __future__ import annotations

import json


def test_trail_details_cycle_and_deep_do_not_crash():
    from src.common.audit_value import details_copy_or_none, trail_details_or_none

    cyclic: dict = {}
    cyclic["self"] = cyclic
    assert trail_details_or_none(cyclic) is None
    assert details_copy_or_none(cyclic) is None
    deep: dict = {}
    node = deep
    for _ in range(200):
        node["n"] = {}
        node = node["n"]
    assert trail_details_or_none(deep) is None


def test_kernel_redact_details_masks_numeric_credentials():
    from src.kernels.audit import _redact_details

    out = _redact_details({
        "otp": 123456, "pin": 4321, "api_key": 98765,
        "nested": [{"password": 12345}], "plain": "hello",
        "note": "password=hunter2secret",
    })
    blob = json.dumps(out)
    for secret in ("123456", "4321", "98765", "12345", "hunter2secret"):
        assert secret not in blob
    assert out["plain"] == "hello"


def test_kernel_redact_details_garbage_never_crashes_or_rides():
    from src.kernels.audit import _redact_details

    cyclic: dict = {"otp": 123456}
    cyclic["self"] = cyclic
    for garbage in (
        cyclic,
        {("k", "secret"): "v"},
        {"x": float("nan")},
        {"x": float("inf")},
        {"b": b"secret-bytes"},
        {"big": 10 ** 5000},
        "not-a-dict",
        [1, 2, 3],
    ):
        out = _redact_details(garbage)
        assert isinstance(out, dict)
        blob = json.dumps(out)
        assert "secret" not in blob and "123456" not in blob


def test_kernel_redact_details_preserves_large_evidence_text():
    from src.kernels.audit import _redact_details

    blob_text = "abcdefgh " * 11_000
    out = _redact_details({"blob": blob_text})
    assert out["blob"] == blob_text


def test_approval_audit_trail_projection_redacts_details():
    import src.gateway.approvals as approvals

    events = [{
        "event_id": "e1", "timestamp": 1.0, "event_type": "x",
        "principal_id": "p", "outcome": "success",
        "details": {
            "action": "workflow.run", "otp": 123456,
            "note": "password=hunter2secret",
            "nested": {"cookie": "session=abc"},
        },
    }, "garbage-row", {"details": "garbage"}]
    trail = approvals.audit_trail_projection(events)
    blob = json.dumps(trail)
    for secret in ("123456", "hunter2secret", "session=abc"):
        assert secret not in blob
    assert trail[0]["action"] == "workflow.run"
