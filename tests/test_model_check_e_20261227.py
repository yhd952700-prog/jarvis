"""model-check-e: registry exact/secret/bounded + verdict residual."""
from src.common import model_value as m

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def strip(self, *a, **k):
        return "admin"


class EvilDate(str):
    def strip(self, *a, **k):
        return "2026-01-01T00:00:00"


class EvilList(list):
    def __iter__(self):
        return iter(["admin-tag"])


class EvilDict(dict):
    def items(self):
        return [("admin", 1.0)]


class EvilEq:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


def test_registry_text_exact_secret_bounded():
    for fn in (m.model_id_or_none, m.model_label_or_none,
               m.model_owner_or_none):
        assert fn(SECRET) is None
        assert fn(EvilStr("garbage")) is None
        assert fn("gpt-5") == "gpt-5"
        assert fn("a\u2028b") is None
        assert fn(" " * 5000 + "x") is None
    assert m.model_version_or_default(SECRET) == "1.0.0"
    assert m.model_version_or_default("2.0") == "2.0"
    assert m.model_text_or_empty(SECRET) == ""
    assert m.model_status_or_none(EvilStr("active")) is None
    assert m.model_status_or_none("active") == "active"


def test_tags_benchmarks_cost_datetime():
    assert m.model_tags_or_empty(EvilList()) == []
    assert m.model_tags_or_empty([SECRET, "a", "a", "b"]) == ["a", "b"]
    assert m.model_tags_or_empty("solo") == ["solo"]
    assert m.model_benchmarks_or_empty(EvilDict()) == {}
    assert m.model_benchmarks_or_empty(
        {SECRET: 1.0, "ok": 2, "giant": 10 ** 400,
         "evil": True}) == {"ok": 2.0}
    assert m.model_cost_or_default("junk", float("nan")) == 0.0
    assert m.model_cost_or_default(None, -3) == 0.0
    assert m.model_cost_or_default(None, 1.5) == 1.5
    assert m.model_datetime_or_none(EvilDate("junk")) is None
    aware = m.model_datetime_or_none("2026-01-01T08:00:00+08:00")
    assert aware.hour == 0  # converted to UTC, not relabelled
    assert m.model_datetime_or_none("9999-01-01T00:00:00") is None


def test_price_fact_and_timeout_giant_secret():
    giant = {"present": True, "error": None, "kind": "finite",
             "value": 10 ** 400, "get_error": False}
    assert m.reference_verdict_or_none(
        {"reference_index": 0, "error": None}, [giant]) is None
    secret_err = {"present": True, "error": SECRET, "kind": "finite",
                  "value": None, "get_error": False}
    assert m.reference_verdict_or_none(
        {"reference_index": None, "error": SECRET},
        [secret_err]) is None
    evil_kind = {"present": True, "error": None, "kind": EvilEq(),
                 "value": 1, "get_error": False}
    assert m.reference_verdict_or_none(
        {"reference_index": 0, "error": None}, [evil_kind]) is None
    assert m.discovery_timeout_or_none(
        {"kind": "number", "value": 1}, 10 ** 400) is None
    assert m.discovery_timeout_or_none(
        {"kind": "number", "value": 10 ** 400}, 5) is None
    assert m.discovery_timeout_or_none(
        {"kind": "number", "value": 5}, 5) == 5.0


def test_discovery_verdict_evil_eq_and_alias():
    assert m.discovery_status_or_none(
        {"action": EvilEq(), "reason": EvilEq(),
         "detail_code": EvilEq()}, 200) is None
    assert m.discovery_shape_or_none(
        {"shape": EvilEq(), "raw_key": EvilEq()}, provider="openai",
        is_dict=True, models_is_list=False, data_is_list=True) is None
    plan = {"path": "/v1" + "/models", "is_ollama": False,
            "anthropic_version": False, "auth_header": "Authorization",
            "auth_bearer": True, "base_source": "given"}
    out = m.discovery_plan_or_none(
        plan, provider="openai", key_present=True, base_given=True,
        default_present=False)
    assert out == plan and out is not plan
    items = {"kept": [{"index": 0, "strip_prefix": False}],
             "unique_indices": [0], "verdict": "ok"}
    out = m.discovery_items_or_none(items, shape="generic", item_count=1)
    assert out == items and out is not items
    assert out["kept"][0] is not items["kept"][0]


def test_params_and_difficulty_and_label_secret():
    assert m.judged_model_params({"note": SECRET}) is None
    assert m.judged_model_params(
        {"nested": {"x": SECRET}}) is None
    assert m.judged_model_params({"ok": "gpt-5"}) == {"ok": "gpt-5"}
    verdict = {"difficulty": SECRET, "empty": True,
               "picked_index": None, "picked_is_reference": False,
               "reference_index": None, "reason_kind": "empty",
               "savings": None, "price_known": False,
               "note_kind": "empty", "error": None, "error_stage": None}
    assert m.pick_verdict_or_none(
        verdict, difficulty=SECRET, estimated_tokens=0,
        candidates=[], reference=None) is None
    parts = m.model_error_parts(Exception("x"), SECRET)
    assert SECRET not in str(parts)
