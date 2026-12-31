"""model-check-g guard: residual shadow/reserved/consistency."""
import math

from src.common import model_value as m


def test_status_or_none_folds_shadow_spelling():
    # or_active already folds these; or_none read None so
    # get_by_status/update_status disagreed with routing.
    assert m.model_status_or_none("disabled\u200b") == "disabled"
    assert m.model_status_or_none("DISABLED") == "disabled"
    assert m.model_status_or_none("\u00a0deprecated ") == "deprecated"
    assert m.model_status_or_none("banana") is None
    assert m.model_status_or_none(None) is None


def test_reserved_identity_spellings_refused():
    for bad in ("null", "NULL", "none", "undefined", "n/a",
                "__unassigned__", "global_legacy", "role:admin",
                "principal:alice"):
        assert m.model_id_or_none(bad) is None, bad
        assert m.model_owner_or_none(bad) is None, bad
    assert m.model_id_or_none("openai/gpt-4") == "openai/gpt-4"
    assert m.model_id_or_none("llama3:8b") == "llama3:8b"
    assert m.model_id_or_none("café-model") == "café-model"
    # free text / tags keep ordinary words
    assert m.model_text_or_empty("null") == "null"


def test_benchmarks_neg_zero_and_huge_score():
    out = m.model_benchmarks_or_empty({"a": -0.0, "b": 1e308,
                                       "c": 92.5})
    assert out["a"] == 0.0 and math.copysign(1.0, out["a"]) > 0
    assert "b" not in out
    assert out["c"] == 92.5


def test_datetime_fullwidth_digits_fold():
    got = m.model_datetime_or_none("２０２６-01-01T00:00:00Z")
    assert got is not None and got.year == 2026
    assert m.model_datetime_or_none("2026-01-01") is None


def test_params_neg_zero_normalized():
    out = m.judged_model_params({"t": -0.0, "nested": {"u": -0.0},
                                 "lst": [-0.0, 1.5]})
    assert math.copysign(1.0, out["t"]) > 0
    assert math.copysign(1.0, out["nested"]["u"]) > 0
    assert math.copysign(1.0, out["lst"][0]) > 0
    assert out["lst"][1] == 1.5
