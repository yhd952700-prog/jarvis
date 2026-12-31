"""forecast-check-d guards: garbage basis crash, evil keys,
invisible-inserted secret, type-name riding, shadow space,
envelope alias refill, -0.0 canonical (forecast_value)."""
import unicodedata

from src.common.forecast_value import (
    forecast_envelope_or_none,
    forecast_error_parts,
    forecast_outcome_or_none,
    forecast_steps_fact,
    forecast_values_facts_or_none,
    forecast_verdict_or_none,
    judged_forecast_params,
    judged_forecast_space,
)

SECRET = "sk-" + "A" * 40


def _verdict(**kw):
    v = {"projected": [4.0], "historical_avg": 2.0,
         "trend": "increasing", "confidence": 0.5,
         "basis_points": 10, "slope": 0.36363636363636365}
    v.update(kw)
    return v


def test_garbage_basis_reads_none_not_crash():
    for basis in ("x", None, [1], {"a": 1}, 2.0, True):
        assert forecast_verdict_or_none(
            _verdict(basis_points=basis)) is None

    class EvilInt(int):
        def __ge__(self, other):
            raise AssertionError("hook ran")
    assert forecast_verdict_or_none(
        _verdict(basis_points=EvilInt(10))) is None
    assert forecast_verdict_or_none(_verdict()) is not None


def test_evil_keys_hooks_never_run():
    armed = []
    class EvilKey(str):
        def __hash__(self):
            if armed:
                raise AssertionError("hash hook ran")
            return hash(str(self))
    v = {EvilKey(k): val for k, val in _verdict().items()}
    env = {EvilKey("ok"): True, EvilKey("result"): 1}
    out = {EvilKey("outcome"): 1}
    armed.append(True)
    assert forecast_verdict_or_none(v) is None
    assert forecast_envelope_or_none(env) is None
    assert forecast_outcome_or_none(out) is None


def test_invisible_inserted_secret_never_rides():
    for ins in ("\ufe0f", "\ufdd0", "\u00a0", "\u034f"):
        s = "sk-" + ins + "A" * 40
        assert judged_forecast_params({"note": s}) is None
        assert s not in (judged_forecast_params({s: 1}) or {})
        parts = forecast_error_parts({"name": s, "message": s,
                                      "reason": s,
                                      "params": {"note": s}})
        assert SECRET[:3] not in parts["name"]
        assert "A" * 40 not in parts["message"]
        assert parts["reason"] is None
        assert parts["params"] == {}
    # legit facts still pass
    assert judged_forecast_params({"steps": {"t": "int", "v": 3}})


def test_type_name_never_rides_facts():
    evil = type(SECRET, (), {})
    assert forecast_steps_fact(evil())["repr"] != SECRET
    fact = forecast_values_facts_or_none([evil()])
    assert fact["values"][0]["type"] != SECRET

    class EvilStr(str):
        pass
    EvilStr.__name__ = SECRET
    fact = forecast_values_facts_or_none(EvilStr("x"))
    assert fact["values_type"] != SECRET
    # legit type names kept
    assert forecast_steps_fact(object())["repr"] == "object"


def test_shadow_space_one_identity():
    nfd = unicodedata.normalize("NFD", "caf\u00e9")
    assert judged_forecast_space(nfd) == \
        judged_forecast_space("caf\u00e9") == "caf\u00e9"
    for shadow in ("abc\ufe0f", "abc\ufdd0", "abc\u034f"):
        assert judged_forecast_space(shadow) is None
    assert judged_forecast_space("global_legacy") == "global_legacy"


def test_envelope_outcome_no_alias_refill_and_negzero():
    env = {"ok": True, "result": {"projected": [1.0]}}
    judged = forecast_envelope_or_none(env)
    env["result"]["projected"].append(99.0)
    assert judged["result"]["projected"] == [1.0]
    out = {"outcome": {"x": [1]}}
    judged_out = forecast_outcome_or_none(out)
    out["outcome"]["x"].append(99)
    assert judged_out["outcome"]["x"] == [1]
    v = forecast_verdict_or_none(_verdict(
        basis_points=0, historical_avg=-0.0, slope=-0.0,
        trend="stable", confidence=-0.0, projected=[-0.0]))
    assert v is not None
    assert str(v["projected"][0]) == "0.0"
    assert str(v["confidence"]) == "0.0"
