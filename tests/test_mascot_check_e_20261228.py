"""Mascot-check-e guards: encoded-word/case shadows, skew, badge."""
from src.common.mascot_value import (
    collaborators_or_empty, detail_or_empty, mascot_id_or_none,
    meta_seq_or_none, past_epoch_or_none, payload_or_none,
    presentation_verdict_or_none, seen_ids_or_empty)

def test_encoded_word_shadow_ids_rejected():
    for bad in ("alice%5fbob", "pay%5finvoice", "%61lice",
                "alice%20bob", "alice%2ealice"):
        assert mascot_id_or_none(bad) is None, bad
    assert mascot_id_or_none("100%") == "100%"
    assert mascot_id_or_none("a\nb") is None
    assert mascot_id_or_none("a\tb") is None
    assert mascot_id_or_none(" bot-1 ") == "bot-1"
    assert mascot_id_or_none("café") == "café"
    assert mascot_id_or_none("中文") == "中文"

def test_case_shadow_duplicates_one_identity():
    assert collaborators_or_empty(["alice", "ALICE", "Alice"]) == ["alice"]
    assert seen_ids_or_empty(["evt-1", "EVT-1"]) == ["evt-1"]
    assert payload_or_none({"Alice": 1, "ALICE": 2}) is None
    assert detail_or_empty({"Prompt": "x", "prompt": "y"}) == {"prompt": "x"}
    assert detail_or_empty({"PROMPT": "x"}) == {"prompt": "x"}

def test_past_epoch_skew_judged():
    assert past_epoch_or_none(9999999999, 1000, skew=float("nan")) is None
    assert past_epoch_or_none(9999999999, 1000, skew=float("inf")) is None
    assert past_epoch_or_none(9999999999, 1000, skew=1e308) is None
    assert past_epoch_or_none(999, 1000, skew="x") is None
    assert past_epoch_or_none(999, 1000, skew=True) is None
    assert past_epoch_or_none(999, 1000, skew=-1) is None
    assert past_epoch_or_none(1200, 1000) == 1200.0
    assert past_epoch_or_none(9999999999, 1000) is None

def _verdict(**over):
    base = {"state": "idle",
            "badge": {"icon": "dot", "tone": "calm"},
            "animation_class": "mascot-anim-idle",
            "reduced_motion_class": "mascot-static",
            "static_badge": "idle", "detail_keys": [],
            "activity_badge": {
                "activity": "collaborating", "label_zh": "协作中",
                "icon": "people", "tone": "calm",
                "animation_class": "mascot-anim-collab",
                "reduced_motion_class": "mascot-static",
                "static_badge": "协作"}}
    base.update(over)
    return base

def test_presentation_badge_shadow_rejected():
    assert presentation_verdict_or_none(_verdict(), "idle", True)
    for key, bad in (("icon", "agent.alice"), ("tone", "calm\ue000"),
                     ("animation_class", "mascot-anim-x\ue000"),
                     ("label_zh", "协作\ue000中"),
                     ("static_badge", "agent.alice")):
        verdict = _verdict()
        verdict["activity_badge"] = {**verdict["activity_badge"], key: bad}
        assert presentation_verdict_or_none(verdict, "idle", True) is None, key
    assert presentation_verdict_or_none(
        _verdict(static_badge="agent.alice"), "idle", True) is None

def test_meta_seq_canonical():
    assert meta_seq_or_none("0001") is None
    assert meta_seq_or_none("1") == 1
