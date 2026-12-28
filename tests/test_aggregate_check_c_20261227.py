"""aggregate-check-c guard: aggregate residual shadow/invisible/
consistency shapes.

Probe-proven 2026-12-27: shadow duplicate task ids double-counted
and garbage/secret task keys counted, the row scan materialised
the whole registry, multiline result text read blank while a
secret straddling the truncation cut rode in part, pool
employee_count disagreed with the KPI rows beside it, judged
values/tokens/groups were unbounded with evil subclass hooks and
shadow token/metric identities, a giant int crashed the numeric
fact and evil int/float hooks fabricated operands, shadow verdict
error hid a typed refusal, -0.0 rode verdicts, and fabricated
summary/CI/cost verdicts (fake count, negative std-dev,
min>max, lower>upper, inconsistent total) rode unchecked.
"""
import unicodedata
from types import SimpleNamespace as NS

import pytest

from src.ai.employee import AgentPool, Employee
from src.common import aggregate_value as av
from src.dual_engine import evaluation_aggregate as ea

TOK = "sk-" + "A" * 32


def _employee():
    emp = object.__new__(Employee)
    emp.name = "Alice"
    emp.agents = {}
    return emp


def test_shadow_duplicate_and_garbage_task_keys():
    out = _employee().aggregate_results({
        "t1": {"status": "completed", "result": "a"},
        "ｔ１": {"status": "completed", "result": "b"},
        "t1 ": {"status": "completed", "result": "c"},
        TOK: {"status": "completed", "result": "d"},
        "!!!": {"status": "completed", "result": "e"},
        "role:x": {"status": "completed", "result": "f"},
        123: {"status": "completed", "result": "g"},
        "café": {"status": "failed", "error": "real"},
    })
    assert out["total_tasks"] == 2
    assert out["completed"] == 1
    assert out["results"] == ["a"]
    assert out["errors"] == ["real"]


def test_aggregate_text_body_and_truncation_secret():
    assert av.aggregate_text("line1\nline2\tok") == "line1\nline2\tok"
    assert av.aggregate_text("café ★ done") == "café ★ done"
    assert av.aggregate_text(unicodedata.normalize(
        "NFD", "café")) == "café"
    assert av.aggregate_text(" " * 20001 + TOK) == ""
    assert av.aggregate_text("a" * 19990 + " " + TOK) == ""
    assert av.aggregate_text("done\u2028next") == ""
    assert av.aggregate_text("done⠀") == ""


def test_pool_count_matches_kpi_rows():
    pool = object.__new__(AgentPool)
    pool.name = "pool"
    fake = NS(generate_kpi_report=lambda: {
        "total_tasks_submitted": 4, "completed_tasks": 3,
        "failed_tasks": 1})
    pool.employees = {"Alice": fake, "Ａｌｉｃｅ": fake,
                      "Bob": object()}
    out = pool.aggregate_pool_kpi()
    assert out["employee_count"] == len(out["employee_kpis"]) == 1
    assert out["total_completed"] == 3


def test_judged_inputs_bounded_exact_canonical():
    assert av.judged_aggregate_values([1] * 100001) is None
    assert av.judged_aggregate_tokens(["done"] * 100001) is None
    assert av.judged_aggregate_tokens([
        "café", unicodedata.normalize("NFD", "café"),
        "ｄｏｎｅ"]) == ["café", "café", "done"]
    assert av.judged_aggregate_tokens(["done⠀"]) is None
    assert av.judged_aggregate_groups(
        [("a", [1]), ("ａ", [2])]) is None
    assert av.judged_aggregate_groups([("!!!", [1])]) is None
    assert av.judged_aggregate_groups([(TOK, [1])]) is None
    assert av.judged_aggregate_groups(
        [("café ★", [1.0])]) == [("café ★", [1.0])]
    hooks = []

    class EvilStr(str):
        def __eq__(self, other):
            hooks.append("eq")
            return True

        def __hash__(self):
            hooks.append("hash")
            return 42

    class EvilList(list):
        def __iter__(self):
            hooks.append("iter")
            return super().__iter__()

    assert av.judged_aggregate_tokens([EvilStr("done")]) is None
    assert av.judged_aggregate_values(EvilList([1])) is None
    assert hooks == []


class FakeClient:
    def __init__(self, verdict):
        self.verdict = verdict
        self.calls = []

    def call(self, *a, **k):
        self.calls.append((a, k))
        return self.verdict


def test_num_fact_giant_evil_and_negative_zero(monkeypatch):
    hooks = []

    class EvilInt(int):
        def __str__(self):
            hooks.append("str")
            return "999"

    fake = FakeClient({"value": "1"})
    monkeypatch.setattr(ea, "default_client", lambda: fake)
    assert ea.judge_mean([10 ** 5000]) == 1.0
    fact = fake.calls[-1][0][2]["values"][0]
    assert fact["t"] == "error"
    assert ea.judge_mean([EvilInt(3)]) == 1.0
    fact = fake.calls[-1][0][2]["values"][0]
    assert fact["t"] == "error"
    assert hooks == []
    assert ea.judge_mean([-0.0]) == 1.0
    assert repr(fake.calls[-1][0][2]["values"][0]["v"]) == "0.0"


def test_verdict_shadow_negative_zero_and_consistency(monkeypatch):
    monkeypatch.setattr(ea, "default_client", lambda: FakeClient(
        {"ｅｒｒｏｒ": "ValueError", "message": "bad operand",
         "value": "2.5"}))
    with pytest.raises(ValueError):
        ea.judge_mean([1.0])
    monkeypatch.setattr(ea, "default_client", lambda: FakeClient(
        {"ｖａｌｕｅ": "-0"}))
    assert repr(ea.judge_mean([1.0])) == "0.0"
    assert av.aggregate_verdict_count({"count": 10 ** 30},
                                       "count") is None
    assert av.aggregate_decode_num({"t": "int", "v": "01"}) is None
    assert av.aggregate_decode_num(
        {"ｔ": "ｉｎｔ", "ｖ": "7"}) == 7
    assert repr(av.aggregate_decode_num(
        {"t": "float", "v": "-0"})) == "0.0"
    monkeypatch.setattr(ea, "default_client", lambda: FakeClient({
        "count": 999, "mean": "1.5", "std_dev": "-1",
        "min": {"t": "float", "v": "5"},
        "max": {"t": "float", "v": "1"},
        "p25": "9", "p50": "1", "p75": "0"}))
    with pytest.raises(ea.EvaluationAggregateContractError):
        ea.judge_summary([1.0, 2.0])
    monkeypatch.setattr(ea, "default_client", lambda: FakeClient(
        {"lower": "5", "upper": "1"}))
    with pytest.raises(ea.EvaluationAggregateContractError):
        ea.judge_confidence_interval([1.0, 2.0], 0.95)
    monkeypatch.setattr(ea, "default_client", lambda: FakeClient({
        "total": {"t": "int", "v": "999"}, "cost": "-5",
        "tokens_per_second": "-1"}))
    with pytest.raises(ea.EvaluationAggregateContractError):
        ea.judge_cost(10, 10, 1, 1, 100)
    monkeypatch.setattr(ea, "default_client", lambda: FakeClient(
        {"value": "-2"}))
    with pytest.raises(ea.EvaluationAggregateContractError):
        ea.judge_std_dev([1.0, 2.0])


def test_envelope_shadow_canonical_and_unwrap():
    assert ea.envelope_space_id("ｇｌｏｂａｌ_ｌｅｇａｃｙ") == \
        ea.GLOBAL_SPACE
    assert ea.envelope_space_id("!!!") == ea.GLOBAL_SPACE
    req = ea.build_request("ｍｅａｎ", "global_legacy", {})
    assert req["method"] == "mean"
    assert ea.unwrap_response(
        {"ｏｋ": True, "ｒｅｓｕｌｔ": 3}) == 3
    with pytest.raises(ea.EvaluationAggregateContractError):
        ea.unwrap_response({"ok": True, "ｅｒｒｏｒ": {
            "name": "X"}, "result": 3})
    hooks = []

    class EvilMap(dict):
        def get(self, key, default=None):
            hooks.append("get")
            return super().get(key, default)

    with pytest.raises(ea.EvaluationAggregateContractError):
        ea.unwrap_response(EvilMap(ok=True, result=3))
    assert hooks == []
