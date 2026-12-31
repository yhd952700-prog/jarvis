"""series-check-c guards: invisible-inserted secret, evil keys,
fact/verdict consistency, garbage expected, envelope alias,
unbounded params scan (20261227)."""
from src.common import series_value as s

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    ran = False

    def __hash__(self):
        EvilStr.ran = True
        return str.__hash__(self)

    def __eq__(self, other):
        EvilStr.ran = True
        return str.__eq__(self, other)


def test_invisible_inserted_secret_refused():
    for ch in ("\ufe0f", "\ufdd0", "\u034f", "\u00a0", "\U000e0100"):
        bad = "sk-" + ch + "A" * 40
        assert s.judged_series_params({"note": bad}) is None
        assert s.series_error_parts(
            {"name": "E", "message": bad})["message"] \
            == "descriptive stats core refused"
        assert s.judged_series_space("sp" + ch + "ace") is None
    # NFD/NFC space is one identity.
    assert s.judged_series_space("cafe\u0301") \
        == s.judged_series_space("caf\u00e9") == "caf\u00e9"
    assert s.judged_series_space("global_legacy") == "global_legacy"


def test_evil_keys_never_run():
    # Construction itself hashes the key; judgement must not.
    fact = {"values": [{EvilStr("t"): "number", "v": 1}]}
    summary = {EvilStr("count"): 0, "mean": 0, "median": 0,
               "std": 0, "min": 0, "max": 0, "sum": 0}
    envelope = {EvilStr("ok"): True, "result": 1}
    EvilStr.ran = False
    assert s.judged_series_params(fact) is None
    assert s.series_summary_verdict_or_none(summary) is None
    assert s.judged_series_envelope_or_none(envelope) is None
    assert EvilStr.ran is False


def test_fact_consistency():
    bad_facts = [
        {"t": "number"},
        {"t": "number", "v": 1, "repr": "999"},
        {"t": "number", "v": 1, "type": "evil"},
        {"t": "bigint"},
        {"t": "bigint", "text": "--123"},
        {"t": "bigint", "text": "\u0661\u0662\u0663"},
        {"t": "bigint", "text": "0001"},
        {"t": "bigint", "text": "123"},
        {"t": "str", "type": "x"},
        {"t": "bool", "repr": "True"},
        {"t": "nonfinite", "repr": "banana"},
        {"t": "overflow", "repr": "1"},
    ]
    for fact in bad_facts:
        assert s.judged_series_params({"values": [fact]}) is None, fact
    good = [
        {"t": "number", "v": 1, "repr": "1"},
        {"t": "number", "v": 1.5},
        {"t": "bigint", "text": str(2**60), "repr": str(2**60)},
        {"t": "nonfinite", "repr": "inf"},
        {"t": "bool"},
        {"t": "other", "type": "Decimal"},
    ]
    for fact in good:
        assert s.judged_series_params({"values": [fact]}) is not None, fact
    # -0.0 normalizes, never a shadow zero.
    out = s.judged_series_params(
        {"values": [{"t": "number", "v": -0.0, "repr": "-0.0"}]})
    assert out["values"][0]["v"] == 0.0
    assert out["values"][0]["repr"] == "0.0"
    assert s.series_element_fact(-0.0)["v"] == 0.0
    assert s.series_element_fact(1, include_repr="x") == \
        {"t": "number", "v": 1}


def test_verdict_consistency_and_garbage_expected():
    # std 0 / tiny with a wide span is fabricated.
    assert s.series_summary_verdict_or_none(
        {"count": 100, "mean": 50, "median": 50, "std": 0,
         "min": 0, "max": 100, "sum": 5000}) is None
    assert s.series_summary_verdict_or_none(
        {"count": 100, "mean": 50, "median": 50, "std": 0.001,
         "min": 0, "max": 100, "sum": 5000}) is None
    # mean 9.9 over [0,10] with count 3 needs two samples > max.
    assert s.series_summary_verdict_or_none(
        {"count": 3, "mean": 9.9, "median": 9.9, "std": 5,
         "min": 0, "max": 10, "sum": 29.7}) is None
    legit = {"count": 3, "mean": 2, "median": 2, "std": 1,
             "min": 1, "max": 3, "sum": 6}
    assert s.series_summary_verdict_or_none(legit, 3) is not None
    # Garbage expected count refuses, never silently unreconciled.
    assert s.series_summary_verdict_or_none(legit, "x") is None
    assert s.series_summary_verdict_or_none(legit, True) is None
    assert s.series_mean_std_verdict_or_none(
        {"mean": 5, "std": 3}, "x") is None
    assert s.series_indices_verdict_or_none(
        {"indices": [0]}, "x") is None
    assert s.series_indices_verdict_or_none(
        {"indices": [10**30]}) is None
    assert s.series_indices_verdict_or_none(
        {"indices": [0, 2]}, 3) == [0, 2]


def test_envelope_alias_and_secret_result():
    result = {"a": [1]}
    env = s.judged_series_envelope_or_none(
        {"ok": True, "result": result})
    result["a"].append(2)
    assert env == {"ok": True, "result": {"a": [1]}}
    assert s.judged_series_envelope_or_none(
        {"ok": True, "result": {"note": SECRET}}) is None
    assert s.judged_series_envelope_or_none(
        {"ok": True, "result": {"count": 0}}) is not None


def test_params_scan_bounded():
    # Giant string refuses before the secret scan, not after 26s.
    assert s.judged_series_params({"x": "a" * 100_001}) is None
    assert s.judged_series_params({"x": float("nan")}) is None
    assert s.judged_series_params({"x": 10**400}) is None
    assert s.judged_series_params({"threshold": {"t": "number", "v": 2}}) \
        is not None
