"""billing-check-e: namespace/encoded Space, shadow text/dups, NaN.

A namespace/Windows/ADS/percent-encoded Space rode beside
the bare Space (identity face already refused them);
PUA/unassigned/leading-mark text rode refusal/params;
case-shadow param keys and unknown models duplicated;
NaN/inf savings read priced and a NaN cap read uncapped.
"""
from src.common import billing_value as bv


def test_space_second_identities_refused():
    for bad in ("agent:alice", "human/alice", "agent.alice",
                "CON", "con.txt", "alice:ads", "alice::$DATA",
                "alice%3aads", "%61lice", "alice.", "a/b"):
        assert bv.judged_billing_space(bad) is None, bad
    assert bv.judged_billing_space("space1") == "space1"
    assert bv.judged_billing_space("café-space") == "café-space"
    assert bv.judged_billing_space("global_legacy") == "global_legacy"
    assert bv.judged_billing_space("console") == "console"


def test_shadow_text_refused():
    assert bv.billing_refusal_text("ok\ue000") == ""
    assert bv.billing_refusal_text("ok\u0378") == ""
    assert bv.billing_refusal_text("\u0301ok") == ""
    assert bv.billing_refusal_text("café ok") == "café ok"
    params = bv.judged_billing_params(
        {"x": "ok\ue000", "y": "\u0301ok", "ok": "café"})
    assert params == {"ok": "café"}


def test_shadow_duplicates_one_copy():
    assert bv.judged_billing_params({"a": 1, "A": 2}) == {"a": 1}
    assert bv.judged_metering_models(
        ["GPT-5", "gpt-5", "real"]) == ["GPT-5", "real"]


def test_nonfinite_never_priced_or_uncapped():
    nan, inf = float("nan"), float("inf")
    assert bv.reconcile_metering_savings([], nan, 5.0) == \
        (None, "unknown_price")
    assert bv.reconcile_metering_savings([], 1.0, inf) == \
        (None, "unknown_price")
    assert bv.reconcile_metering_savings([], 1.0, 5.0) == (4.0, "priced")
    view = bv.reconcile_metering_cap(False, False, nan, 5.0, True, [])
    assert view["capped"] is True
    assert view["usage_ratio"] is None
    assert view["cost_complete"] is False
