"""render-check-b guards 20261227: pdf render adapter/verdict fail closed."""
import pytest

from src.common import pdf_render as pr
from src.dual_engine import pdf_render_judgement as c

S = "SECRETXYZ"


def test_envelope_and_build_judged():
    assert c.envelope_space_id({"api_key": S}) == "global_legacy"
    assert c.envelope_space_id("x" * 100000) == "global_legacy"
    assert c.envelope_space_id("space-1") == "space-1"
    for method, space, params in (
        (["x"], "global_legacy", {}),
        ("evil_" + S, "global_legacy", {}),
        ("scale_gate", "global_legacy", "abc"),
        ("scale_gate", {"api_key": S}, {}),
        ("scale_gate", "x" * 100000, {}),
    ):
        with pytest.raises(Exception) as ei:
            c.build_request(method, space, params)
        assert S not in str(ei.value)
    req = c.build_request(
        "scale_gate", "global_legacy", {"api_key": S, "scale": {"kind": "finite"}})
    assert S not in repr(req)
    assert req["params"]["scale"] == {"kind": "finite"}


def test_unwrap_judged():
    for resp in ("junk", {"ok": False, "error": "junk" + S},
                 {"ok": False, "error": {"name": {"api_key": S},
                                          "message": {"t": S}}}):
        with pytest.raises(c.PdfRenderContractError) as ei:
            c.unwrap_response(resp)
        assert S not in str(ei.value)
    with pytest.raises(c.PdfRenderRefusalError) as ei:
        c.unwrap_response({"ok": False, "error": {
            "name": "PdfRenderCoreError", "reason": "space_mismatch",
            "message": "no", "params": {"api_key": S}}})
    assert ei.value.reason == "space_mismatch"
    assert S not in repr(ei.value.params)
    assert c.unwrap_response({"ok": True, "result": {"action": "proceed"}}) == {
        "action": "proceed"}


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError("boom " + S)

    with pytest.raises(c.SidecarUnavailableError) as ei:
        c.PdfRenderClient(boom).call("scale_gate", "global_legacy", {})
    assert S not in str(ei.value)

    calls = []

    class Side:
        def call(self, *a, **k):
            calls.append(a)
            return "junk"

    with pytest.raises(c.SidecarUnavailableError):
        c.sidecar_transport(Side())(
            {"space_id": "global_legacy", "method": "scale_gate", "params": {}})
    with pytest.raises(c.SidecarUnavailableError):
        c.sidecar_transport(Side())(
            {"space_id": {"api_key": S}, "method": ["x"], "params": "abc"})
    assert len(calls) == 1  # garbage envelope never reaches sidecar

    class Side2:
        def call(self, *a, **k):
            raise RuntimeError("down " + S)

    with pytest.raises(c.SidecarUnavailableError) as ei:
        c.sidecar_transport(Side2())(
            {"space_id": "global_legacy", "method": "scale_gate", "params": {}})
    assert S not in str(ei.value)
    with pytest.raises(Exception) as ei:
        c.judge("scale_gate", "abc")
    assert S not in str(ei.value)


def test_verdict_refill_judged(monkeypatch):
    for verdict in ("junk", {}, {"action": {"api_key": S}},
                    {"action": "proceed", "extra": S}):
        monkeypatch.setattr(pr._contract, "judge",
                            lambda m, p, v=verdict: v)
        with pytest.raises(c.PdfRenderContractError) as ei:
            pr.render_pdf_page(b"%PDF-1.4 x", 0, scale=2.0)
        assert S not in str(ei.value)


def test_status_verdict_judged(monkeypatch):
    monkeypatch.setattr(pr._contract, "judge", lambda m, p: {
        "action": "status", "engine": {"api_key": S}, "enabled": "false",
        "version_source": "version", "max_pdf_mb": "x", "max_pages": -1})
    with pytest.raises(c.PdfRenderContractError) as ei:
        pr.pdf_render_status()
    assert S not in str(ei.value)
    monkeypatch.setattr(pr._contract, "judge", lambda m, p: {
        "action": "status", "engine": "pypdfium2", "enabled": False,
        "version_source": "none", "max_pdf_mb": 20, "max_pages": 300})
    status = pr.pdf_render_status()
    assert status["enabled"] is False and status["version"] is None
