"""image-check 2026-12-27: dual-engine image adapters judged."""
import pytest
from src.dual_engine import image_format_judgement as fmt
from src.dual_engine import media_image_judgement as med

MODS = [(fmt, "allowed", "ImageFormatCoreError"),
        (med, "providers", "MediaImageCoreError")]

@pytest.mark.parametrize("mod,method,core", MODS)
def test_envelope_and_build(mod, method, core):
    assert mod.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert mod.envelope_space_id("x" * 100000) == "global_legacy"
    assert mod.envelope_space_id("s1") == "s1"
    with pytest.raises(Exception) as e:
        mod.build_request(["x"], "s1", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(Exception):
        mod.build_request("nope_SECRET", "s1", {})
    req = mod.build_request(method, "s1", {"api_key": "SECRET", "ok": 1})
    assert req["params"] == {"ok": 1}
    with pytest.raises(Exception):
        mod.build_request(method, {"a": "SECRET"}, {})
    with pytest.raises(Exception):
        mod.build_request(method, "s1", "bare")

@pytest.mark.parametrize("mod,method,core", MODS)
def test_unwrap(mod, method, core):
    with pytest.raises(Exception):
        mod.unwrap_response("x")
    with pytest.raises(Exception) as e:
        mod.unwrap_response({"ok": False, "error": {
            "name": {"a": "SECRET"}, "message": {"b": "SECRET"},
            "params": {"api_key": "SECRET"}}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(Exception) as e:
        mod.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "bad", "message": "no",
            "params": {"api_key": "SECRET", "n": 1}}})
    assert e.value.params == {"n": 1}

@pytest.mark.parametrize("mod,method,core", MODS)
def test_sidecar_zero_touch_and_echo(mod, method, core):
    calls = []
    class SC:
        def call(self, *a, **k):
            calls.append(a); raise RuntimeError("SECRET boom")
    t = mod.sidecar_transport(SC())
    with pytest.raises(Exception):
        t({"space_id": {"api_key": "SECRET"}, "method": method, "params": {}})
    assert calls == []
    with pytest.raises(Exception) as e:
        t({"space_id": "s1", "method": method, "params": {}})
    assert "SECRET" not in str(e.value)
    class SC2:
        def call(self, *a, **k): return "junk"
    with pytest.raises(Exception):
        mod.sidecar_transport(SC2())(
            {"space_id": "s1", "method": method, "params": {}})
