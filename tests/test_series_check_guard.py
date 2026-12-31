"""series-check guard: descriptive series shapes fail closed."""
import pytest

S = "SECRETXYZ"


class EvilInt(int):
    def __repr__(self):
        return S


class EvilIter:
    def __iter__(self):
        raise RuntimeError(S)


def test_element_and_walk_judged():
    from src.common.descriptive_stats import (
        numeric_element_fact, numeric_values_facts)
    assert S not in repr(numeric_element_fact(EvilInt(3)))
    assert numeric_element_fact(10 ** 100000)["t"] == "overflow"
    assert numeric_values_facts(EvilIter()) is None
    assert numeric_values_facts(iter(range(1_000_001))) is None
    assert numeric_values_facts([1, 2])["values"][0]["v"] == 1


def test_envelope_judged():
    from src.dual_engine.descriptive_stats import (
        DescriptiveStatsContractError, build_request,
        envelope_space_id, unwrap_response)
    assert envelope_space_id({"api_key": S}) == "global_legacy"
    with pytest.raises(DescriptiveStatsContractError) as e:
        build_request(["x"], "s", {})
    assert S not in str(e.value)
    req = build_request("summary", "s", {"api_key": S, "values": []})
    assert "api_key" not in req["params"]
    with pytest.raises(DescriptiveStatsContractError):
        unwrap_response([])
    with pytest.raises(DescriptiveStatsContractError) as e:
        unwrap_response({"ok": False, "error": {
            "name": {"x": S}, "message": {"y": S}}})
    assert S not in str(e.value)


def test_transport_and_sidecar_no_echo_no_touch():
    from src.dual_engine.descriptive_stats import (
        DescriptiveStatsClient, sidecar_transport)
    def bad(req):
        raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        DescriptiveStatsClient(bad).call("summary", "s", {})
    assert S not in str(e.value)
    touched = []
    class Side:
        def call(self, *a, **k):
            touched.append(a)
            return {"outcome": {}}
    with pytest.raises(Exception):
        sidecar_transport(Side())({"space_id": {"x": S},
                                  "method": "bogus",
                                  "params": {"api_key": S}})
    assert touched == []


def _patch(monkeypatch, result):
    import src.dual_engine.descriptive_stats as contract
    class Client:
        def call(self, method, space, params):
            return result
    monkeypatch.setattr(contract, "default_client", lambda: Client())


def test_summary_verdict_tamper_refused(monkeypatch):
    from src.common.descriptive_stats import (
        DescriptiveStatsError, descriptive_summary)
    for bad in [
            {"count": 2, "mean": float("nan"), "median": 1,
             "std": 0, "min": 1, "max": 1, "sum": 2},
            {"count": True, "mean": 1, "median": 1, "std": 0,
             "min": 1, "max": 1, "sum": 1},
            {"count": 0, "mean": 5, "median": 0, "std": 0,
             "min": 0, "max": 0, "sum": 0},
            {"count": 999, "mean": 1, "median": 1, "std": 0,
             "min": 1, "max": 1, "sum": 999},
            {"count": 2, "mean": 1, "median": 1, "std": -1,
             "min": 1, "max": 1, "sum": 2},
            {"count": 2, "mean": {"x": S}, "median": 1, "std": 0,
             "min": 1, "max": 1, "sum": 2}]:
        _patch(monkeypatch, bad)
        with pytest.raises(DescriptiveStatsError) as e:
            descriptive_summary([1, 1])
        assert S not in str(e.value)


def test_mean_std_and_indices_verdict(monkeypatch):
    from src.common.descriptive_stats import (
        DescriptiveStatsError, mean_sample_std,
        zscore_outlier_indices)
    _patch(monkeypatch, {"mean": 1, "std": -2})
    with pytest.raises(DescriptiveStatsError):
        mean_sample_std([1, 1])
    for bad in [{"indices": [-1]}, {"indices": [999]},
                {"indices": [True]}, {"indices": ["1"]},
                {"indices": [1, 1]}, {"indices": "1"}]:
        _patch(monkeypatch, bad)
        with pytest.raises(DescriptiveStatsError):
            zscore_outlier_indices([1, 100])
    _patch(monkeypatch, {"indices": [1]})
    assert zscore_outlier_indices([1, 100]) == [1]


def test_evil_walk_neutral_error(monkeypatch):
    from src.common.descriptive_stats import (
        DescriptiveStatsError, descriptive_summary)
    _patch(monkeypatch, {})
    with pytest.raises(DescriptiveStatsError) as e:
        descriptive_summary(EvilIter())
    assert S not in str(e.value)
