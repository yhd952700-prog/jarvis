"""metric-check-c guards (20261227 residual): dual-engine metric
contracts (agreement/evaluation/system) envelope/build/unwrap/
transport shapes + metrics_value huge-int/groups. Prior metrics
batches (observability/reliability/registry/counters/text) not
redone. Garbage fails closed, secrets never echo."""
import pytest

from src.common import metrics_value as mv
from src.dual_engine import agreement_metrics as agree
from src.dual_engine import evaluation_metrics as ev
from src.dual_engine import system_metrics_judgement as sysm

CONTRACTS = [
    (agree, "cohens_kappa", "AgreementMetricsCoreError",
     agree.AgreementMetricsContractError,
     agree.AgreementMetricsRefusalError, agree.AgreementMetricsClient),
    (ev, "accuracy", "EvaluationMetricsCoreError",
     ev.EvaluationMetricsContractError,
     ev.EvaluationMetricsRefusalError, ev.EvaluationMetricsClient),
    (sysm, "system_metrics", "SystemMetricsCoreError",
     sysm.SystemMetricsContractError,
     sysm.SystemMetricsRefusalError, sysm.SystemMetricsClient),
]
SECRET = "mc-secret"


def test_envelope_container_never_rides():
    for mod, *_ in CONTRACTS:
        assert mod.envelope_space_id({"token": SECRET}) == "global_legacy"
        assert mod.envelope_space_id(["x"]) == "global_legacy"
        assert mod.envelope_space_id("x" * 100000) == "global_legacy"
        assert mod.envelope_space_id("space-a") == "space-a"
        assert mod.envelope_space_id(None) == "global_legacy"


def test_build_garbage_fails_closed_secret_params_drop():
    for mod, method, _core, err, _ref, _client in CONTRACTS:
        with pytest.raises(err):
            mod.build_request(["x"], "global_legacy", {})
        with pytest.raises(err) as caught:
            mod.build_request({"token": SECRET}, "global_legacy", {})
        assert SECRET not in str(caught.value)
        with pytest.raises(err):
            mod.build_request(method, "global_legacy", "abc")
        req = mod.build_request(
            method, "global_legacy",
            {"api_key": SECRET, "values": [1, 2]})
        assert SECRET not in repr(req)
        assert req["params"] == {"values": [1, 2]}


def test_unwrap_garbage_never_crashes_or_echoes():
    for mod, _m, core, err, ref, _client in CONTRACTS:
        for bad in ["junk", None, 42, {"ok": False, "error": "junk"},
                    {"ok": "false", "error": {"name": {"t": SECRET},
                                              "message": [SECRET]}}]:
            with pytest.raises(err) as caught:
                mod.unwrap_response(bad)
            assert SECRET not in str(caught.value)
        assert mod.unwrap_response({"ok": True, "result": 3}) == 3
        with pytest.raises(ref) as caught:
            mod.unwrap_response({"ok": False, "error": {
                "name": core, "reason": "bad_input",
                "message": "nope", "params": {"api_key": SECRET}}})
        assert caught.value.reason == "bad_input"
        assert SECRET not in repr(getattr(caught.value, "params", {}))


def test_transport_and_sidecar_never_echo_or_crash():
    for mod, method, _core, _err, _ref, client in CONTRACTS:
        def boom(_req):
            raise RuntimeError(SECRET)
        with pytest.raises(Exception) as caught:
            client(boom).call(method, "global_legacy", {})
        assert SECRET not in str(caught.value)
        with pytest.raises(Exception) as caught:
            client(lambda _r: "junk").call(method, "global_legacy", {})
        assert SECRET not in str(caught.value)

        class Fake:
            def call(self, *_a, **_k):
                return "junk"
        with pytest.raises(Exception) as caught:
            mod.sidecar_transport(Fake())(
                {"space_id": {"token": SECRET}, "method": method,
                 "params": {"api_key": SECRET}})
        assert SECRET not in str(caught.value)

        seen = {}

        class FakeOk:
            def call(self, ipc, payload, space_id=None):
                seen.update(payload)
                return {"outcome": {"score": 1}}
        out = mod.sidecar_transport(FakeOk())(
            {"space_id": "global_legacy", "method": method,
             "params": {"api_key": SECRET, "values": [1]}})
        assert out == {"ok": True, "result": {"score": 1}}
        assert SECRET not in repr(seen)


def test_metrics_value_huge_int_and_groups_bounded():
    huge = 10 ** 400
    assert mv.finite_or_none(huge) is None
    assert mv.duration_or_none(huge) is None
    assert mv.count_or_zero(huge) == 0.0
    assert mv.gauge_or_none(huge) is None
    assert mv.rate_or_none(huge) is None
    assert mv.audit_health(
        {"oldest_inflight_age_seconds": huge, "failing": True}) == (0.0, 1.0)
    groups = mv.groups_or_empty(["a" * 100000, "b\nc", "men", "women"])
    assert groups == ["men", "women"]
    assert mv.groups_or_empty("men") == ["men"]
