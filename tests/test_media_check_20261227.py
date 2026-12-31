"""media-check 2026-12-27: dual-engine media-video adapter judged."""
import pytest
from src.dual_engine import media_video_judgement as m

def test_envelope_and_build():
    assert m.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id("s1") == "s1"
    with pytest.raises(Exception) as e:
        m.build_request(["x"], "s1", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(Exception) as e:
        m.build_request("nope_SECRET", "s1", {})
    assert "SECRET" not in str(e.value)
    req = m.build_request("params", "s1", {"api_key": "SECRET", "ok": 1})
    assert req["params"] == {"ok": 1}
    with pytest.raises(Exception):
        m.build_request("params", {"a": "SECRET"}, {})
    with pytest.raises(Exception):
        m.build_request("params", "s1", "bare")

def test_unwrap():
    with pytest.raises(Exception):
        m.unwrap_response("x")
    with pytest.raises(Exception) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": {"a": "SECRET"}, "message": {"b": "SECRET"},
            "params": {"api_key": "SECRET"}}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(Exception) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "MediaVideoCoreError", "reason": "bad",
            "message": "no", "params": {"api_key": "SECRET", "n": 1}}})
    assert e.value.params == {"n": 1}
    assert e.value.reason == "bad"

def test_sidecar_zero_touch_and_echo():
    calls = []
    class SC:
        def call(self, *a, **k):
            calls.append(a); raise RuntimeError("SECRET boom")
    t = m.sidecar_transport(SC())
    with pytest.raises(Exception):
        t({"space_id": {"api_key": "SECRET"}, "method": "params",
           "params": {}})
    assert calls == []
    with pytest.raises(Exception) as e:
        t({"space_id": "s1", "method": "params", "params": {}})
    assert "SECRET" not in str(e.value)
    class SC2:
        def call(self, *a, **k): return "junk"
    with pytest.raises(Exception):
        m.sidecar_transport(SC2())(
            {"space_id": "s1", "method": "params", "params": {}})

def test_client_transport_echo_and_judge_params():
    def boom(request):
        raise RuntimeError("SECRET")
    with pytest.raises(Exception) as e:
        m.MediaVideoClient(boom).call("params", "s1", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(Exception):
        m.MediaVideoClient(lambda r: {"ok": True, "result": r}).call(
            "params", "s1", "bare")
