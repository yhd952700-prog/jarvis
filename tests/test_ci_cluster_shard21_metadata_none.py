"""ci-cluster-shard21: judged-to-None metadata values.

judged_jsonable nulls split-secret/labelled values before
each metadata wrapper's own clean can drop/refuse the key,
so {"note": SPLIT} read {"note": None} in capability,
cost and quota metadata (CI 52734254767, 3 reds).
Original None fields and list slots must keep.
"""
import sys

sys.path.insert(0, ".")

from src.common.agent_value import clean_record, response_clean
from src.common.capability_value import metadata_or_none
from src.common.cost_value import cost_metadata_or_empty
from src.common.limit_value import judged_quota_metadata
from src.common.log_value import prune_judged_none

SPLIT = "sk- " + "a" * 40


def test_prune_judged_none_keeps_original_none_and_list_slots():
    original = {"x": None, "y": [None, {"note": SPLIT}],
                "z": {"a": None}}
    cleaned = {"x": None, "y": [None, {"note": None}],
               "z": {"a": None}}
    assert prune_judged_none(original, cleaned) == {
        "x": None, "y": [None, {}], "z": {"a": None}}


def test_capability_split_secret_value_refuses_whole():
    assert metadata_or_none({"note": SPLIT}) is None
    assert metadata_or_none({"note": SPLIT, "ok": 1}) is None
    assert metadata_or_none({SPLIT: "x"}) == {}
    assert metadata_or_none({"x": None, "y": "ok"}) == {
        "x": None, "y": "ok"}


def test_cost_and_quota_split_secret_keys_drop():
    assert cost_metadata_or_empty(
        {"note": SPLIT, "author": "me",
         "nested": {"memo": SPLIT, "keep": "yes"}}) == {
             "author": "me", "nested": {"keep": "yes"}}
    assert judged_quota_metadata(
        {"note": SPLIT,
         "nested": {"note": SPLIT, "team": "ops"}}) == {
             "nested": {"team": "ops"}}
    assert cost_metadata_or_empty({"x": None}) == {"x": None}
    assert judged_quota_metadata({"x": None}) == {"x": None}


def test_agent_record_and_response_still_prune():
    assert clean_record({"note": "my pin is 1234",
                         "ok": 1}) == {"ok": 1}
    assert response_clean([{"note": "my pin is 1234",
                            "ok": 1}]) == [{"ok": 1}]
