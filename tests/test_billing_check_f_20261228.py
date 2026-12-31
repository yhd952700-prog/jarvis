"""billing-check-f: entity identity, unicode wrap, params, negatives.

Entity/injection/edge/unicode-dot spellings rode beside the
bare Space/model identity; NBSP-wrapped spellings read the
true identity; GLOBAL_LEGACY case shadow did not fold;
params carried unsafe ints and numbered secret keys and a
garbage prefix hid the real entry; negative amounts read
uncapped/priced in reconciliation.
"""
from src.common import billing_value as bv

BAD_IDENTITIES = (
    "alice&ampbob", "alice&copybob", "alice;bob", "alice|bob",
    "alice,bob", ".alice", "alice..bob", "[alice]",
    "alice\u3002bob",
)


def test_entity_injection_edge_identities_refused():
    for bad in BAD_IDENTITIES:
        assert bv.judged_billing_space(bad) is None, bad
        assert bv.judged_billing_identity(bad) is None, bad
    assert bv.judged_metering_models(
        ["alice&ampbob", "real"]) == ["real"]
    assert bv.judged_billing_space("space1") == "space1"
    assert bv.judged_billing_space("caf\u00e9-space") == \
        "caf\u00e9-space"
    assert bv.judged_billing_identity("llama3:8b") == "llama3:8b"
    assert bv.judged_billing_identity("AT&T") == "AT&T"
    assert bv.judged_billing_identity(
        "meta-llama/Llama-3") == "meta-llama/Llama-3"


def test_unicode_wrap_and_legacy_fold():
    assert bv.judged_billing_space("\u00a0alice\u00a0") is None
    assert bv.judged_billing_space("alice\u3000") is None
    assert bv.judged_billing_identity("\u00a0alice\u00a0") is None
    assert bv.judged_billing_space(" alice ") == "alice"
    assert bv.judged_billing_space("GLOBAL_LEGACY") == \
        "global_legacy"


def test_params_unsafe_int_and_numbered_secret_keys():
    params = bv.judged_billing_params({
        "n": 9007199254740993, "jwt0": "x", "apikey2": "y",
        "database_url2": "z", "token_count": 3, "ok": 1,
        "nested": {"m": 9007199254740993, "keep": 2}})
    assert params == {"token_count": 3, "ok": 1,
                      "nested": {"keep": 2}}


def test_params_garbage_prefix_hides_nothing():
    garbage = {f"bad{i}": "sk-abcdefgh12345678"
               for i in range(2000)}
    garbage["real"] = 42
    assert bv.judged_billing_params(garbage) == {"real": 42}
    listed = bv.judged_billing_params(
        {"x": ["sk-abcdefgh12345678"] * 2000 + [42]})
    assert listed == {"x": [42]}


def test_negative_amounts_never_uncapped_or_priced():
    view = bv.reconcile_metering_cap(
        False, False, 10.0, -5.0, True, [])
    assert view["capped"] is True
    assert view["usage_ratio"] is None
    assert view["cost_complete"] is False
    assert bv.reconcile_metering_savings([], -5.0, 10.0) == \
        (None, "unknown_price")
    assert bv.reconcile_metering_savings([], True, 5.0) == \
        (None, "unknown_price")
    assert bv.reconcile_metering_savings([], 1.0, 5.0) == \
        (4.0, "priced")
