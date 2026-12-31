"""candidate-check guard: candidate residual shapes fail closed."""
import os
import tempfile

import pytest

from src.ai import auto_pick as ap
from src.common.candidate_value import (
    judged_candidate, judged_pool, price_or_none)


class EvilEq(str):
    def __eq__(self, other):
        raise RuntimeError("SECRET-eq")
    __hash__ = str.__hash__


class EvilEqTrue(str):
    def __eq__(self, other):
        return True
    __hash__ = str.__hash__


def test_price_huge_and_astronomical_unknown():
    for bad in (10 ** 400, 10 ** 30, 1e30, 1_000_001, 1_000_001.0):
        assert price_or_none(bad) is None, bad
        c = judged_candidate({"model_id": "a", "model_name": "A",
                              "price_per_1k_tokens": bad})
        assert c["price_per_1k_tokens"] is None, bad
    assert price_or_none(0) == 0.0
    assert price_or_none(0.5) == 0.5
    r = ap.pick_model("hi", candidates=[
        {"model_id": "m1", "model_name": "M",
         "price_per_1k_tokens": 10 ** 400}],
        default_model={"model_id": "m1", "model_name": "M",
                       "price_per_1k_tokens": 0.5})
    assert r["model_id"] == "m1" and r["price_known"] is False


def test_price_source_exact_text_only():
    for bad in (EvilEq("registry"), EvilEqTrue("evil"), ["registry"],
                {"k": "SECRET"}, 1, None):
        c = judged_candidate({"model_id": "a", "model_name": "A",
                              "price_source": bad})
        assert c["price_source"] == "unknown", bad
    ok = judged_candidate({"model_id": "a", "model_name": "A",
                           "price_per_1k_tokens": 0.5,
                           "price_source": "catalog_proxy"})
    assert ok["price_source"] == "catalog_proxy"


def test_pool_garbage_first_valid_not_dropped():
    pool = judged_pool([{"bad": i} for i in range(5000)] +
                       [{"model_id": "good", "model_name": "G"}])
    assert [c["model_id"] for c in pool] == ["good"]
    pool = judged_pool([{"model_id": f"m{i}", "model_name": "M"}
                        for i in range(1000)])
    assert len(pool) == 256


def test_discover_price_failure_row_isolated(monkeypatch):
    import src.ai.model_router as mr

    class Prof:
        model_id = "m1"
        model_name = "M1"

    monkeypatch.setattr(mr, "catalog_from_store",
                        lambda: {"a": Prof(), "b": Prof()})
    monkeypatch.setattr(
        ap, "_registry_price",
        lambda name: (_ for _ in ()).throw(RuntimeError("SECRET-price")))
    out = ap._discover_candidates()
    assert out == [{"model_id": "m1", "model_name": "M1",
                    "price_per_1k_tokens": None,
                    "price_source": "unknown"}]


def test_discover_garbage_first_and_default_beyond_cap(monkeypatch):
    import src.ai.model_config as mc
    import src.ai.model_router as mr

    class Bad:
        @property
        def model_id(self):
            raise RuntimeError("SECRET-prof")

    class Prof:
        model_id = "good"
        model_name = "Good"

    monkeypatch.setattr(
        mr, "catalog_from_store",
        lambda: {**{f"b{i}": Bad() for i in range(300)},
                 "good": Prof()})
    monkeypatch.setattr(ap, "_registry_price", lambda name: 0.25)
    out = ap._discover_candidates()
    assert [c["model_id"] for c in out] == ["good"]

    class Store:
        def list_models(self):
            return ([{"id": f"m{i}", "model": "M", "is_default": False}
                     for i in range(300)] +
                    [{"id": "def1", "model": "Def", "is_default": True}])

    monkeypatch.setattr(mc, "get_model_config_store", lambda: Store())
    ref = ap._discover_default(
        [{"model_id": "x", "model_name": "X",
          "price_per_1k_tokens": 0.1, "price_source": "registry"}])
    assert ref["model_id"] == "def1"


def test_settings_write_onto_directory_neutral():
    d = tempfile.mkdtemp()
    with pytest.raises(ValueError) as exc:
        ap.set_auto_pick_settings(True, d)
    assert "SECRET" not in str(exc.value)
    assert os.listdir(d) == []
    p = os.path.join(d, "s.json")
    assert ap.set_auto_pick_settings(True, p) == {"enabled": True}
    assert ap.get_auto_pick_settings(p) == {"enabled": True}
