from src.ai.providers import (ProviderHTTPError, ProviderHealthRegistry,
    _attempt_failure_reason, _CHAIN_REASON_TEXT, _KIND_TEXT_GAPS)

def _exc():
    return ProviderHTTPError("x", status_code=402, upstream_kind="quota_exhausted",
        upstream_reason="billing", upstream_hints={"retryable": False,
        "should_compress": False, "should_rotate_credential": True,
        "should_fallback": True}, upstream_detail="SECRET-TEXT")

def test_attempts_carry_reason_and_hints_no_raw():
    item = _attempt_failure_reason(_exc())
    assert item["upstream_reason"] == "billing"
    assert item["upstream_hints"]["should_rotate_credential"] is True
    assert "SECRET-TEXT" not in str(item["upstream_hints"])

def test_health_snapshot_and_event_carry_reason_hints():
    events = []
    from src.ai.providers import register_circuit_listener, _circuit_listeners
    reg = ProviderHealthRegistry(failure_threshold=1)
    register_circuit_listener(events.append)
    try:
        reg.record_failure("k", reason="billing", hints=_exc().upstream_hints)
    finally:
        _circuit_listeners.remove(events.append)
    snap = reg.snapshot()[0]
    assert snap["last_reason"] == "billing"
    assert snap["last_hints"]["should_fallback"] is True
    assert events and events[0]["reason"] == "billing"

def test_kind_text_gaps_registered_not_invented():
    for kind in ("content_policy_blocked", "data_policy_denied",
                 "guardrail_blocked", "provider_policy_blocked",
                 "model_entitlement", "region_blocked", "payload_too_large",
                 "image_corrupt", "image_too_large", "format_error",
                 "ssl_cert_verification", "upstream_blocked"):
        assert kind in _KIND_TEXT_GAPS
        assert kind not in _CHAIN_REASON_TEXT
