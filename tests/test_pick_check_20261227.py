"""pick-check guard: selection residual shapes fail closed."""
import json, os, tempfile
import pytest
from pydantic import ValidationError
from src.ai.auto_pick import _price_fact, get_auto_pick_settings, pick_model, set_auto_pick_settings
from src.common.candidate_value import judged_candidate, judged_pool, text_or_empty
from src.gateway.model_hub_api import AutoPickSettingsRequest


class EvilDict(dict):
    def get(self, k, d=None):
        raise RuntimeError("SECRET-hook")


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("SECRET-strip")


def test_settings_api_strict_bool():
    for v in ("yes", 1, "on", "true"):
        with pytest.raises(ValidationError):
            AutoPickSettingsRequest(enabled=v)
    assert AutoPickSettingsRequest(enabled=True).enabled is True
    assert AutoPickSettingsRequest(enabled=False).enabled is False


def test_settings_write_and_stored_exact():
    p = os.path.join(tempfile.mkdtemp(), "s.json")
    for v in ("yes", 1, "on", ["x"]):
        assert set_auto_pick_settings(v, p) == {"enabled": False}
    assert set_auto_pick_settings(True, p) == {"enabled": True}
    for stored in ("yes", "on", 2, ["x"]):
        with open(p, "w") as f:
            json.dump({"enabled": stored}, f)
        assert get_auto_pick_settings(p) == {"enabled": False}, stored
    with open(p, "w") as f:
        json.dump({"enabled": 1}, f)
    assert get_auto_pick_settings(p) == {"enabled": True}  # legacy int


def test_candidate_whitelist_identity_price():
    assert judged_candidate({"model_id": None, "model_name": "X"}) is None
    assert judged_candidate({"model_id": "a"}) is None
    c = judged_candidate({"model_id": "a", "model_name": "A",
                          "price_per_1k_tokens": -5, "api_key": "SECRET",
                          "price_source": "evil"})
    assert c == {"model_id": "a", "model_name": "A",
                 "price_per_1k_tokens": None, "price_source": "unknown"}
    for bad in ({"k": "SECRET"}, float("nan"), float("inf"), True, "abc", EvilStr("0.5")):
        c = judged_candidate({"model_id": "a", "model_name": "A",
                              "price_per_1k_tokens": bad})
        assert c["price_per_1k_tokens"] is None, bad
    ok = judged_candidate({"model_id": "a", "model_name": "A",
                           "price_per_1k_tokens": 0.5, "price_source": "registry"})
    assert ok["price_per_1k_tokens"] == 0.5 and ok["price_source"] == "registry"


def test_pool_bounded_deduped_exact():
    pool = judged_pool([{"model_id": "a", "model_name": "A"}] * 3 +
                       [{"model_id": f"m{i}", "model_name": "M"} for i in range(1000)])
    assert len(pool) == 256 and pool[0]["model_id"] == "a"
    assert judged_pool([EvilDict(model_id="a", model_name="A")]) == []
    assert judged_candidate(EvilDict()) is None
    assert judged_candidate({"model_id": EvilStr("a"), "model_name": "A"}) is None
    assert text_or_empty(EvilStr("hi")) == ""
    assert len(text_or_empty("x" * 500000)) <= 200000


def test_price_fact_garbage_unknown():
    for bad in (True, -5, float("nan"), {"k": 1}):
        f = _price_fact({"price_per_1k_tokens": bad})
        assert f["present"] is False and f["value"] is None, bad
    assert _price_fact(EvilDict())["present"] is False
    assert _price_fact({"price_per_1k_tokens": 0.5})["value"] == 0.5


def test_pick_never_fake_or_secret():
    r = pick_model("hi", candidates=[
        {"model_id": None, "model_name": None, "price_per_1k_tokens": -100,
         "api_key": "SECRET"},
        {"model_id": "m1", "model_name": "Model One", "price_per_1k_tokens": 0.5}],
        default_model={"model_id": "m1", "model_name": "Model One",
                       "price_per_1k_tokens": 0.5})
    assert r["model_id"] == "m1" and "SECRET" not in json.dumps(r)
