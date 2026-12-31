"""rule-check guards: dual rule adapters judge shapes fail-closed."""
import pytest

from src.dual_engine import alert_rule as A
from src.dual_engine import email_rules_judgement as E

SECRET = "s3cr3t-value"
CASES = [
    (A, "check", "AlertRuleCoreError", "alert rule"),
    (E, "email_rules", "EmailRulesCoreError", "email rules"),
]


@pytest.mark.parametrize("mod,method,core,label", CASES)
def test_envelope_and_build_judged(mod, method, core, label):
    assert SECRET not in mod.envelope_space_id({"api_key": SECRET})
    assert len(mod.envelope_space_id("x" * 100000)) <= 128
    assert mod.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(Exception) as e:
        mod.build_request(["x"], "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(Exception) as e:
        mod.build_request("nope-" + SECRET, "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(Exception):
        mod.build_request(method, "global_legacy", "abc")
    req = mod.build_request(
        method, "global_legacy",
        {"api_key": SECRET, "enabled": True, "threshold": 3.5,
         "operator": "gt", "count": 2, "rows": [0, 1]})
    assert SECRET not in repr(req)
    assert req["params"]["enabled"] is True
    assert req["params"]["threshold"] == 3.5
    assert req["params"]["rows"] == [0, 1]
    with pytest.raises(Exception):
        mod.build_request(method, "x" * 100000, {})
    with pytest.raises(Exception):
        mod.build_request(method, "a b", {})
    with pytest.raises(Exception):
        mod.build_request(method, None, {})


@pytest.mark.parametrize("mod,method,core,label", CASES)
def test_unwrap_judged(mod, method, core, label):
    with pytest.raises(Exception) as e:
        mod.unwrap_response("junk")
    assert "malformed" in str(e.value)
    with pytest.raises(Exception) as e:
        mod.unwrap_response({"ok": False, "error": {
            "name": {"k": SECRET}, "message": ["m", SECRET]}})
    assert SECRET not in str(e.value)
    with pytest.raises(Exception) as e:
        mod.unwrap_response({"ok": False, "error": "junk-" + SECRET})
    assert SECRET not in str(e.value)
    with pytest.raises(Exception) as e:
        mod.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "bad_shape", "message": "no",
            "params": {"api_key": SECRET, "count": 2}}})
    assert e.value.reason == "bad_shape"
    assert SECRET not in repr(getattr(e.value, "params", {}))
    assert mod.unwrap_response({"ok": True, "result": 7}) == 7


@pytest.mark.parametrize("mod,method,core,label", CASES)
def test_client_sidecar_judged(mod, method, core, label):
    client_cls = [v for k, v in vars(mod).items()
                  if k.endswith("Client")][0]

    def boom(req):
        raise RuntimeError("down " + SECRET)

    with pytest.raises(Exception) as e:
        client_cls(boom).call(method, "global_legacy", {})
    assert SECRET not in str(e.value)
    assert "RuntimeError" in str(e.value)

    class Fake:
        def __init__(self, outcome):
            self.calls = 0
            self.outcome = outcome

        def call(self, *a, **k):
            self.calls += 1
            return self.outcome

    fake = Fake({"outcome": {"action": "continue"}})
    with pytest.raises(Exception):
        mod.sidecar_transport(fake)(
            {"space_id": {"api_key": SECRET},
             "method": method, "params": {}})
    assert fake.calls == 0
    fake = Fake("junk-outcome")
    with pytest.raises(Exception) as e:
        mod.sidecar_transport(fake)(
            {"space_id": "global_legacy",
             "method": method, "params": {}})
    assert "malformed" in str(e.value)

    class BoomSide:
        def call(self, *a, **k):
            raise RuntimeError("side " + SECRET)

    with pytest.raises(Exception) as e:
        mod.sidecar_transport(BoomSide())(
            {"space_id": "global_legacy",
             "method": method, "params": {}})
    assert SECRET not in str(e.value)

    class RefuseSide:
        def call(self, *a, **k):
            raise RuntimeError(f"{core}[bad_shape]: refused")

    out = mod.sidecar_transport(RefuseSide())(
        {"space_id": "global_legacy", "method": method, "params": {}})
    assert out["error"]["reason"] == "bad_shape"


def test_email_judge_params_judged():
    with pytest.raises(Exception) as e:
        E.judge("email_rules", "global_legacy", "abc")
    assert SECRET not in str(e.value)
