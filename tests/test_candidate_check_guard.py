import os, tempfile
from src.ai.auto_pick import get_auto_pick_settings, pick_model, set_auto_pick_settings

def test_false_string_never_enables():
    p=os.path.join(tempfile.mkdtemp(),"s.json")
    assert set_auto_pick_settings("false",p)=={"enabled":False}
    assert get_auto_pick_settings(p)=={"enabled":False}
    assert get_auto_pick_settings(["x"])=={"enabled":False}
    try:
        set_auto_pick_settings(True,["x"]); assert False
    except ValueError: pass

def test_bare_string_candidates_not_split():
    r=pick_model("hi",candidates="abc")
    assert r["model_id"] is None

def test_container_identity_never_rides():
    r=pick_model(["hi"],candidates=[{"model_id":["x"],"model_name":{"t":"secret"},"price_per_1k_tokens":True}])
    assert r["model_id"] is None and r["model_name"] is None
    assert "secret" not in r["reason"] and r["price_known"] is False

def test_valid_candidate_still_picked():
    r=pick_model("hi",candidates=[{"model_id":"m1","model_name":"Model One","price_per_1k_tokens":0.5}])
    assert r["model_id"]=="m1" and r["price_known"] is True
