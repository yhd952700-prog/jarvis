"""ci-cluster shard25: judged-None shell residual faces.

judged_jsonable turns secret strings into None first; downstream
faces that then look for split-secret text (agent clean_record)
or expect '' (context judged_profile_value) missed entirely:
split-secret records returned {} instead of refusing, profile
notes rode as {'note': None} instead of {'note': ''}.
"""
from src.common import agent_value as A
import src.common.context_value as cv


def test_agent_split_secret_record_refuses_whole():
    assert A.clean_record({"note": "s.k-live123456789"}) is None
    assert A.response_clean([{"note": "s.k-live123456789"}]) is None
    # Labelled (non split-secret) still prunes, keeps siblings.
    assert A.clean_record({"note": "my pin is 1234", "ok": 1}) == {"ok": 1}
    # Secret-named key dropped by judged does not refuse siblings.
    assert A.clean_record(
        {"api_key": "s.k-live123456789", "ok": 1}) == {"ok": 1}
    assert A.clean_record({"note": "hello", "ok": 1}) == {
        "note": "hello", "ok": 1}


def test_context_profile_secret_note_empty_string():
    assert cv.judged_profile_value(
        {"note": "%73k-" + "A" * 32}) == {"note": ""}
    assert cv.judged_profile_value(
        {"note": "sk&#45;" + "A" * 32}) == {"note": ""}
    assert cv.judged_profile_value(
        {"note": "100% coverage"}) == {"note": "100% coverage"}
    # Original None / numbers keep shape, not blanked.
    assert cv.judged_profile_value({"a": None, "n": 1}) == {
        "a": None, "n": 1}
    assert cv.judged_profile_value(
        {"outer": {"note": "%73k-" + "A" * 32}}) == {
        "outer": {"note": ""}}
