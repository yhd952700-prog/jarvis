"""failure-check guards: model-failure contract/adapter shapes fail closed."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from src.ai import llm_support as ls
from src.dual_engine import model_failure as mf
from src.dual_engine.computer import ComputerContractError

SECRET = "SECRETXYZ"


def test_envelope_space_garbage_reads_global():
    assert mf.envelope_space_id({"k": SECRET}) == "global_legacy"
    assert mf.envelope_space_id([SECRET]) == "global_legacy"
    assert mf.envelope_space_id("x" * 100000) == "global_legacy"
    assert mf.envelope_space_id(" sp ") == "sp"
    assert mf.envelope_space_id("") == "global_legacy"


def test_build_request_garbage_fails_closed_no_echo():
    with pytest.raises(mf.ModelFailureContractError) as exc:
        mf.build_request({"m": SECRET}, "sp", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(mf.ModelFailureContractError):
        mf.build_request("describe", "sp", "abc")
    req = mf.build_request(
        "describe", "sp",
        {"hits": {"quota": True}, "x": {"api_key": SECRET}})
    assert SECRET not in repr(req)
    assert req["params"]["hits"] == {"quota": True}


def test_unwrap_garbage_fails_closed_no_echo():
    for bad in ("nope", {"ok": False, "error": "boom " + SECRET},
                {"ok": False, "error": {"name": {"n": SECRET},
                                         "message": {"m": SECRET}}}):
        with pytest.raises(mf.ModelFailureContractError) as exc:
            mf.unwrap_response(bad)
        assert SECRET not in str(exc.value)
    with pytest.raises(mf.ModelFailureRefusalError) as exc:
        mf.unwrap_response({"ok": False, "error": {
            "name": "ModelFailureCoreError", "reason": "bad",
            "message": "m", "params": {"api_key": SECRET}}})
    assert SECRET not in repr(exc.value.params)


def test_client_transport_garbage_no_echo():
    with pytest.raises(ComputerContractError):
        mf.ModelFailureClient(None).call("describe", "sp", {})
    with pytest.raises(ComputerContractError):
        mf.ModelFailureClient(lambda r: "nope").call("describe", "sp", {})

    def boom(_req):
        raise RuntimeError("down " + SECRET)

    with pytest.raises(ComputerContractError) as exc:
        mf.ModelFailureClient(boom).call("describe", "sp", {})
    assert SECRET not in str(exc.value)


def test_sidecar_transport_garbage_no_echo():
    class Fake:
        def call(self, *a, **k):
            return {"outcome": {"source": "judged", "label": "L",
                                 "advice": "A"}}

    with pytest.raises(ComputerContractError):
        mf.sidecar_transport(Fake())(
            {"space_id": {"s": SECRET}, "method": "describe",
             "params": "abc"})

    class Bad:
        def call(self, *a, **k):
            return "nope"

    with pytest.raises(ComputerContractError):
        mf.sidecar_transport(Bad())(
            {"space_id": "sp", "method": "describe", "params": {}})

    class Raise:
        def call(self, *a, **k):
            raise RuntimeError("core down " + SECRET)

    with pytest.raises(ComputerContractError) as exc:
        mf.sidecar_transport(Raise())(
            {"space_id": "sp", "method": "describe", "params": {}})
    assert SECRET not in str(exc.value)


def test_adapter_verdict_garbage_fails_closed_no_echo():
    cases = [
        "nope",
        {"source": "judged", "label": {"l": SECRET},
         "advice": ["a", SECRET]},
        {"source": "judged"},
        {"source": {"s": SECRET}},
    ]
    for verdict in cases:
        with patch.object(mf, "judge", return_value=verdict):
            with pytest.raises(RuntimeError) as exc:
                ls.describe_model_failure(RuntimeError("quota"))
            assert SECRET not in str(exc.value)
    with patch.object(mf, "judge", return_value={
            "source": "judged", "advice": {"a": SECRET}}):
        with pytest.raises(RuntimeError) as exc:
            ls._retry_advice([{"error": "timeout"}])
        assert SECRET not in str(exc.value)


def test_retry_failed_garbage_rows_not_char_split():
    seen = {}

    def fake_judge(_m, _s, params):
        seen.update(params)
        return {"source": "judged", "advice": "ok"}

    with patch.object(mf, "judge", side_effect=fake_judge):
        assert ls._retry_advice("timeout") == "ok"
        assert seen["transient_hit"] is False
        assert ls._retry_advice(
            [{"error": {"e": SECRET}}, "x", None, 42,
             {"error": "timeout"}]) == "ok"
        assert seen["transient_hit"] is True
