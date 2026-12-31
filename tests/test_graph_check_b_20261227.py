"""graph-check-b 20261227 guards: exact outcome, judged
copies, bounded/secret errors, evil keys, reconciled
refuse_field, bounded indices/counts."""
from src.common.graph_value import (
    graph_verdict_or_none as G,
    summary_verdict_or_none as S,
)

SEC = "sk-" + "A" * 40


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("success")


class EvilKey(str):
    def endswith(self, *a):
        raise RuntimeError("hook")



def test_outcome_exact_and_copy():
    assert G("build_outcome",
             {"error": None, "code": None, "outcome": EvilEq()},
             {}) is None
    verdict = {"error": None, "code": None, "outcome": "success"}
    judged = G("build_outcome", verdict, {})
    verdict["outcome"] = "HACKED"
    assert judged["outcome"] == "success"
    # legit still passes
    assert G("build_outcome",
             {"error": None, "code": None, "outcome": "fail"},
             {})["outcome"] == "fail"


def test_error_bounded_secret_and_evil_keys():
    assert G("load_gate", {"error": SEC, "code": None},
             {"x_error": SEC}) is None
    giant = "x" * 100000
    assert G("load_gate", {"error": giant, "code": None},
             {"x_error": giant}) is None
    # evil facts key hook never runs; legit error still judged
    assert G("load_gate", {"error": "e", "code": None},
             {EvilKey("x_error"): "e", "y_error": "e"}) == {
                 "error": "e", "code": None}
    assert G("build_outcome",
             {EvilKey("error"): None, "code": None,
              "outcome": "success"}, {}) is None


def test_summary_copy_and_bounds():
    verdict = {"action": "summary_slice", "chosen": [0]}
    judged = S(verdict, {"phase": "summary_slice",
                         "ranked": [0, 1]})
    verdict["chosen"].append(99)
    assert judged["chosen"] == [0]
    big = list(range(200000))
    assert S({"action": "summary_slice", "chosen": big},
             {"phase": "summary_slice", "ranked": big}) is None
    assert S({"action": "graph", "active": [10 ** 30],
              "expired": [], "dropped_cross_space": 0},
             {"phase": "graph", "items_is_list": True,
              "rows": [{"is_dict": True,
                        "entry_index": 10 ** 30}]}) is None


def test_refuse_field_reconciled_and_counts_bounded():
    facts = {"phase": "graph", "items_is_list": True,
             "rows": [{"is_dict": True, "entry_index": 0,
                       "missing_field": 1}]}
    assert S({"action": "refuse_field", "field_index": 3},
             facts) is None
    assert S({"action": "refuse_field", "field_index": 1},
             facts) == {"action": "refuse_field",
                        "field_index": 1}
    assert G("status_finalize",
             {"error": None, "code": None,
              "include_counts": True, "nodes": 10 ** 30,
              "links": 0},
             {"nodes_len": 10 ** 30, "links_len": 0}) is None
    assert G("status_finalize",
             {"error": None, "code": None,
              "include_counts": True, "nodes": 5, "links": 2},
             {"nodes_len": 5, "links_len": 2})["nodes"] == 5
