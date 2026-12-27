"""alert-check-d guards: dual-engine alert adapters residual."""
import pytest

from src.dual_engine import alert_sinks_judgement as sinks
from src.dual_engine import alerts_list_judgement as listing
from src.dual_engine import balance_alerts as balance

SECRET = "SECRET-VALUE"
CASES = [
    (sinks, "alert_sinks_judgement", "AlertSinksCoreError",
     sinks.AlertSinksContractError, sinks.AlertSinksClient),
    (listing, "list", "AlertsListCoreError",
     listing.AlertsListContractError, listing.AlertsListClient),
    (balance, "judge", "BalanceAlertsCoreError",
     balance.BalanceAlertsContractError, balance.BalanceAlertsClient),
]


def test_envelope_and_build_judged():
    for mod, method, _core, err, _client in CASES:
        if hasattr(mod, "envelope_space_id"):
            assert mod.envelope_space_id({"api_key": SECRET}) == "global_legacy"
            assert mod.envelope_space_id("x" * 100000) == "global_legacy"
            assert mod.envelope_space_id(" space-1 ") == "space-1"
            assert mod.envelope_space_id(None) == "global_legacy"
        with pytest.raises(Exception) as exc:
            mod.build_request(method, "x" * 100000)
        assert SECRET not in str(exc.value)
        with pytest.raises(err) as exc:
            mod.build_request(["x"], "global_legacy")
        assert SECRET not in str(exc.value)
        with pytest.raises(err) as exc:
            mod.build_request("SECRET_METHOD", "global_legacy")
        assert "SECRET_METHOD" not in str(exc.value)
        with pytest.raises(err):
            mod.build_request(method, "global_legacy", "abc")
        req = mod.build_request(
            method, "global_legacy",
            {"api_key": SECRET, "phase": "x", "count": 2})
        assert req["params"] == {"phase": "x", "count": 2}
        assert SECRET not in str(req)


def test_unwrap_judged():
    for mod, _m, core, err, _c in CASES:
        with pytest.raises(err):
            mod.unwrap_response([])
        with pytest.raises(err) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": {"k": SECRET}, "message": [SECRET]}})
        assert SECRET not in str(exc.value)
        with pytest.raises(Exception) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": core, "reason": "bad", "message": "no",
                "params": {"api_key": SECRET, "phase": "x"}}})
        assert SECRET not in str(exc.value)
        assert SECRET not in str(getattr(exc.value, "params", {}))
        assert mod.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_transport_and_sidecar_judged():
    for mod, method, core, _err, client in CASES:
        def boom(_req):
            raise RuntimeError(SECRET + " boom")
        with pytest.raises(Exception) as exc:
            client(boom).call(method, "global_legacy", {})
        assert SECRET not in str(exc.value)

        touched = []

        class Sidecar:
            def call(self, *args, **kwargs):
                touched.append((args, kwargs))
                return []

        transport = mod.sidecar_transport(Sidecar())
        for req in (
                {"space_id": {"api_key": SECRET}, "method": method,
                 "params": {}},
                {"space_id": "global_legacy", "method": ["x"],
                 "params": {}},
                {"space_id": "global_legacy", "method": method,
                 "params": "abc"},
                "garbage"):
            with pytest.raises(Exception) as exc:
                transport(req)
            assert SECRET not in str(exc.value)
        assert touched == []

        class Refusing:
            def call(self, *args, **kwargs):
                raise RuntimeError(core + "[bad]: no")

        out = mod.sidecar_transport(Refusing())(
            {"space_id": "global_legacy", "method": method,
             "params": {"api_key": SECRET, "phase": "x"}})
        assert out["ok"] is False
        assert SECRET not in str(out)

        class Echo:
            def call(self, *args, **kwargs):
                raise RuntimeError(SECRET + " boom")

        with pytest.raises(Exception) as exc:
            mod.sidecar_transport(Echo())(
                {"space_id": "global_legacy", "method": method,
                 "params": {}})
        assert SECRET not in str(exc.value)


def test_judge_bare_params_fail_closed():
    for mod, method, _core, err, _c in CASES:
        if not hasattr(mod, "judge"):
            continue
        args = (method, "global_legacy", "abc") if mod is listing else (method, "abc")
        with pytest.raises(Exception) as exc:
            mod.judge(*args)
        assert not isinstance(exc.value, (ValueError, TypeError)) \
            or isinstance(exc.value, err)
