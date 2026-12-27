# docs/SOCIAL-CHECK-20261226.md residual batch c
import pytest

from src.common.social_value import (
    soc_error_code, soc_platform_row, soc_url_or_raise)
from src.dual_engine import social_queue_judgement as m
from src.dual_engine.computer import SidecarUnavailableError


def test_envelope_container_and_huge_read_global():
    assert m.envelope_space_id({"token": "SECRET"}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" s1 ") == "s1"
    assert m.envelope_space_id("") == "global_legacy"


def test_build_request_garbage_fail_closed_no_secret():
    with pytest.raises(m.SocialQueueContractError) as e:
        m.build_request(["x"], "s", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(m.SocialQueueContractError):
        m.build_request("social_queue", "s", "abc")
    req = m.build_request("social_queue", "s", {
        "phase": "add", "access_token": "SECRET", "nested": {"k": "v"}})
    assert "SECRET" not in repr(req)
    assert req["params"].get("phase") == "add"


def test_unwrap_garbage_no_repr_no_crash():
    with pytest.raises(m.SocialQueueContractError):
        m.unwrap_response(["x"])
    with pytest.raises(m.SocialQueueContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": ["SECRET"], "message": {"t": "SECRET"}}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(m.SocialQueueContractError):
        m.unwrap_response({"ok": False, "error": {
            "name": "SocialQueueCoreError", "reason": "r",
            "message": "m", "params": ["SECRET"]}})


def test_transport_exceptions_do_not_echo():
    def boom(request):
        raise RuntimeError("SECRET")
    with pytest.raises(SidecarUnavailableError) as e:
        m.SocialQueueClient(boom).call("social_queue", "s", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(SidecarUnavailableError):
        m.SocialQueueClient(None).call("social_queue", "s", {})

    class Bad:
        def call(self, *a, **k):
            raise RuntimeError("SECRET")
    with pytest.raises(SidecarUnavailableError) as e2:
        m.sidecar_transport(Bad())(
            {"space_id": "s", "method": "social_queue", "params": {}})
    assert "SECRET" not in str(e2.value)

    class BadOutcome:
        def call(self, *a, **k):
            return ["x"]
    with pytest.raises(SidecarUnavailableError):
        m.sidecar_transport(BadOutcome())(
            {"space_id": "s", "method": "social_queue", "params": {}})


def test_url_and_error_code_garbage_judged():
    with pytest.raises(ValueError, match="invalid social"):
        soc_url_or_raise("https://[::1/bad")
    assert soc_error_code("9" * 5000) is None
    assert soc_error_code("190") == 190
    assert soc_error_code(10**30) is None


def test_platform_row_order_bounded():
    row = soc_platform_row({"id": "x", "order": -999999999,
                            "official": True})
    assert 0 <= row["order"] <= 99
    row2 = soc_platform_row({"id": "x", "order": 10**30})
    assert row2["order"] == 99
