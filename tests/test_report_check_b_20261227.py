"""Report contract residual judgement (report-check-b 20261227)."""
import pytest
from src.dual_engine import (
    artifact_report as a, data_report_judgement as d,
    eval_report as e, intel_report_judgement as i,
    usage_report as u)
from src.dual_engine.computer import SidecarUnavailableError

MODS = [d, i, a, u]
SECRET = {"api_key": "SECRET123"}

@pytest.mark.parametrize("m", MODS)
def test_envelope_judged(m):
    assert m.envelope_space_id(SECRET) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" sp ") == "sp"
    assert m.envelope_space_id("") == "global_legacy"

@pytest.mark.parametrize("m", MODS)
def test_build_judged(m):
    method = sorted(m.METHODS)[0]
    for bad in [(["x"], "sp", {}), ("evilSECRET", "sp", {}),
                (method, "sp", "abc"), (method, SECRET, {})]:
        with pytest.raises(Exception) as ei:
            m.build_request(*bad)
        assert "SECRET" not in str(ei.value)
    req = m.build_request(method, "sp", {"api_key": "SECRET123", "ok": 1})
    assert req["params"] == {"ok": 1}

@pytest.mark.parametrize("m", MODS)
def test_unwrap_judged(m):
    assert m.unwrap_response({"ok": True, "result": 3}) == 3
    for resp in ["junk", {"ok": False, "error": "junk"},
                 {"ok": False, "error": {"name": SECRET,
                  "message": SECRET, "reason": "r", "params": SECRET}}]:
        with pytest.raises(Exception) as ei:
            m.unwrap_response(resp)
        assert "SECRET" not in str(ei.value)
        assert "SECRET" not in str(getattr(ei.value, "params", ""))

@pytest.mark.parametrize("m", MODS + [e])
def test_client_and_sidecar_judged(m):
    method = sorted(m.METHODS)[0]
    cls = [v for k, v in vars(m).items()
           if k.endswith("Client") and k != "Transport"][0]
    def boom(req):
        raise RuntimeError("SECRET123 boom")
    with pytest.raises(SidecarUnavailableError) as ei:
        cls(boom).call(method, "sp", {})
    assert "SECRET" not in str(ei.value)
    reached = []
    class SC:
        def call(self, *args, **kw):
            reached.append(args)
            return {"outcome": 1}
    with pytest.raises(SidecarUnavailableError):
        m.sidecar_transport(SC())(
            {"space_id": SECRET, "method": ["x"], "params": "abc"})
    assert reached == []
    class SC2:
        def call(self, *args, **kw):
            return "junk"
    with pytest.raises(SidecarUnavailableError):
        m.sidecar_transport(SC2())(
            {"space_id": "sp", "method": method, "params": {}})
    class SC3:
        def call(self, *args, **kw):
            raise RuntimeError("SECRET123 boom")
    with pytest.raises(SidecarUnavailableError) as ei:
        m.sidecar_transport(SC3())(
            {"space_id": "sp", "method": method, "params": {}})
    assert "SECRET" not in str(ei.value)
