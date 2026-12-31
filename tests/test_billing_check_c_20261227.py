"""billing-check-c: exact secret-free billing shapes.

Residuals: evil-eq gate failure/pricing status rode raw,
evil str strip forged identity, secret-shaped space/
identity/params/error text rode, evil method container
admitted unknown methods, savings echoed raw model
identities, evil outcome kinds forged mock prefix /
unknown-source / note, adapters trusted evil mappings
and exception hooks/class names.
"""
import pytest

from src.common import billing_value as bv

SECRET = "sk-" + "a" * 40


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class EvilStr(str):
    def strip(self, *args):
        return "admin-model"


def test_gate_and_pricing_exact():
    with pytest.raises(RuntimeError):
        bv.metering_gate_failure({"failure": EvilEq(), "ok": True})
    assert bv.metering_gate_failure(
        {"failure": "disabled", "ok": False}) == "disabled"
    assert bv.judged_pricing_status(EvilEq()) == "unknown_price"
    assert bv.judged_pricing_status("priced") == "priced"
    assert bv.judged_metering_verdict_tokens(EvilStr("123")) is None
    assert bv.judged_metering_tokens(True) is None


def test_identity_space_params_error_secret_free():
    assert bv.judged_billing_identity(EvilStr("bogus")) is None
    assert bv.judged_billing_identity(SECRET) is None
    assert bv.judged_billing_identity(" " * 100000 + "x") is None
    assert bv.judged_billing_identity("gpt-x") == "gpt-x"
    assert bv.judged_billing_space(SECRET) is None
    params = bv.judged_billing_params(
        {"note": SECRET, "nested": {"x": SECRET}, "ok": 1,
         SECRET: 2, "rows": [SECRET, "fine"]})
    assert SECRET not in repr(params)
    assert params["ok"] == 1
    parts = bv.billing_error_parts(
        {"name": SECRET, "message": SECRET, "reason": SECRET},
        SECRET)
    assert SECRET not in repr(parts)


def test_method_container_exact():
    class EvilContains:
        def __contains__(self, key):
            return True

    assert bv.judged_billing_method(
        "evil_method", EvilContains()) is None
    assert bv.judged_billing_method(
        "price", frozenset({"price"})) == "price"
    assert bv.judged_billing_method(
        EvilStr("price"), frozenset({"price"})) is None


def test_metering_outcome_kinds_exact(monkeypatch):
    from src.cost import metering as m

    class EvilBool:
        def __bool__(self):
            raise RuntimeError(SECRET)

    with pytest.raises(RuntimeError) as caught:
        m._raise_selected({"error_source": EvilBool()}, {})
    assert SECRET not in str(caught.value)

    monkeypatch.setattr(m, "_judge", lambda *a, **k: EvilEq())
    assert m.mock_metering_enabled() is False

    # savings: raw secret/container/huge models never echo
    monkeypatch.setattr(
        "src.common.savings_value.savings_tokens", lambda v: v)
    monkeypatch.setattr(m, "_estimate", lambda *a: 1.0)
    monkeypatch.setattr(m, "_judge", lambda *a, **k: {
        "mock": True, "unknown_actual": True,
        "actual_cost": "1", "baseline_cost": "2",
        "savings": "1", "pricing_status": "priced",
        "message_kind": EvilEq()})
    with pytest.raises(ValueError):
        m.savings_estimate(tokens_in=1, tokens_out=1,
                           actual_model=SECRET,
                           baseline_model="gpt-x")
    out = m.savings_estimate(tokens_in=1, tokens_out=1,
                             actual_model="gpt-x",
                             baseline_model="gpt-y")
    assert out["message"] == ""
    assert out["unknown_models"] == ["gpt-x"]


def test_adapters_evil_mapping_and_exception():
    from src.dual_engine import cost_metering_judgement as c
    from src.dual_engine import economy_billing as e

    class EvilDict(dict):
        def get(self, key, default=None):
            return {"ok": True, "result": SECRET}.get(key, default)

    for mod in (c, e):
        with pytest.raises(Exception):
            mod.unwrap_response(EvilDict(ok=False))

    class Boom:
        def call(self, *args, **kwargs):
            raise RuntimeError(SECRET)

    req = {"space_id": "global_legacy",
           "method": sorted(c.METHODS)[0], "params": {}}
    with pytest.raises(Exception) as caught:
        c.sidecar_transport(Boom())(req)
    assert SECRET not in str(caught.value)

    class EvilOutcome:
        def call(self, *args, **kwargs):
            return EvilDict(outcome={"x": 1})

    with pytest.raises(Exception):
        c.sidecar_transport(EvilOutcome())(req)
    with pytest.raises(Exception):
        c.sidecar_transport(Boom())(EvilDict(**req))
