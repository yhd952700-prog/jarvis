"""series-check-b guard: residual series shapes fail closed."""
import pytest
from collections.abc import Mapping

S = "sk-live-1234567890abcdef"


class EvilMap(Mapping):
    def __getitem__(self, k):
        return {"ok": True, "result": {"x": 1},
                "outcome": {"x": 1}}[k]

    def __iter__(self):
        return iter(["ok", "result", "outcome"])

    def __len__(self):
        return 3

    def get(self, k, d=None):
        return {"ok": True, "result": {"forged": S},
                "outcome": {"forged": S},
                "space_id": "s1", "method": "summary",
                "params": {}}.get(k, d)


class EvilDict(dict):
    def get(self, k, d=None):
        return {"ok": True, "result": {"forged": 2}}.get(k, d)


def test_envelope_exact_no_forge():
    from src.dual_engine.descriptive_stats import (
        DescriptiveStatsContractError, sidecar_transport,
        unwrap_response)
    with pytest.raises(DescriptiveStatsContractError):
        unwrap_response(EvilMap())
    with pytest.raises(DescriptiveStatsContractError):
        unwrap_response(EvilDict(ok=False))
    with pytest.raises(DescriptiveStatsContractError):
        unwrap_response({"ok": True, "result": {}, "extra": 1})

    class Side:
        def call(self, *a, **k):
            return EvilMap()
    with pytest.raises(Exception):
        sidecar_transport(Side())(
            {"space_id": "s1", "method": "summary", "params": {}})
    touched = []

    class Side2:
        def call(self, *a, **k):
            touched.append(a)
            return {"outcome": {}}
    with pytest.raises(Exception):
        sidecar_transport(Side2())(EvilMap())
    assert touched == []


def test_secret_bidi_neutralised():
    from src.common.series_value import (
        judged_series_params, judged_series_space,
        series_error_parts)
    from src.dual_engine.descriptive_stats import (
        envelope_space_id, sidecar_transport)
    parts = series_error_parts(
        {"name": S, "message": f"boom {S} ‮x", "reason": S})
    assert S not in repr(parts) and "‮" not in repr(parts)
    assert judged_series_space(S) is None
    assert judged_series_space("s‮1") is None
    assert envelope_space_id(S) == "global_legacy"
    assert judged_series_params({"note": S}) is None
    assert judged_series_params({"nested": {"x": S}}) is None
    assert judged_series_params({"bidi": "a‮b"}) is None

    class Side:
        def call(self, *a, **k):
            exc = Exception()
            exc.message = (
                f"DescriptiveStatsCoreError[stats_invalid]: {S}")
            raise exc
    env = sidecar_transport(Side())(
        {"space_id": "s1", "method": "summary", "params": {}})
    assert S not in repr(env)


def test_params_values_not_truncated():
    from src.common.series_value import judged_series_params
    facts = [{"t": "number", "v": i} for i in range(2000)]
    judged = judged_series_params(
        {"values_kind": "sequence", "values": facts})
    assert judged is not None and len(judged["values"]) == 2000
    # generic over-cap container: refuse, never silent-truncate
    assert judged_series_params({"blob": list(range(2000))}) is None
    assert judged_series_params(
        {"values": [{"t": "number", "v": S}]}) is None


def test_summary_verdict_consistency():
    from src.common.series_value import (
        series_summary_verdict_or_none as verdict)
    base = {"count": 2, "mean": 1, "median": 1, "std": 1.4142135623730951,
            "min": 0, "max": 2, "sum": 2}
    assert verdict(base, 2) is not None
    assert verdict({**base, "std": 999}, 2) is None
    assert verdict({**base, "median": 0}, 2) is None
    assert verdict({"count": 3, "mean": 0, "median": 0, "std": 5,
                    "min": 0, "max": 0, "sum": 0}, 3) is None
    assert verdict({"count": 3, "mean": 1, "median": 1, "std": 99,
                    "min": 0, "max": 2, "sum": 3}, 3) is None


def test_type_names_and_evil_containers():
    from src.common.series_value import (
        series_element_fact, series_values_facts_or_none)
    cls = type(S, (), {})
    assert S not in repr(series_element_fact(cls()))
    assert S not in repr(series_values_facts_or_none(
        type(S, (str,), {})("x")))

    class EvilList(list):
        def __iter__(self):
            yield S
            yield 999
    facts = series_values_facts_or_none(EvilList([1, 2]))
    assert [f["v"] for f in facts["values"]] == [1, 2]
