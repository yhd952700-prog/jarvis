"""Encoding residual surfaces fail closed (encoding-check 20261227).

utf16-slice + html-text dual adapters trusted tampered shapes:
container Space stringified into the envelope, unhashable method
crashed, secret params rode IPC, non-mapping response/error
crashed unwrap with container reprs riding, transport/sidecar
exceptions echoed, missing sidecar outcome crashed, and caller
verdict backfill was unjudged (range -1/999 wrapped, whole on
slice crashed, marker whole_prefix="false" truthy, html token
indices -1/999 crashed/wrapped, empty verdict for nonempty
input).  Probes temp-only, fake transport/judge.
"""
from __future__ import annotations

import pytest

SECRET = "sk-encoding-probe-secret"


def _utf16_params(**over):
    params = {
        "mode": "slice",
        "unit_classes": [0, 0, 0, 0, 0],
        "cp_units": [1, 1, 1, 1, 1],
        "cp_space": [0, 0, 0, 0, 0],
        "text_ok": True,
        "text_type": "str",
        "text_sized": True,
        "text_len": 5,
        "start": {"kind": "int", "text": "0", "type": "int"},
        "end": {"kind": "int", "text": "2", "type": "int"},
    }
    params.update(over)
    return params


def test_utf16_envelope_shapes_fail_closed():
    from src.dual_engine import utf16_slice as u

    assert SECRET not in u.envelope_space_id({"api_key": SECRET})
    assert u.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert u.envelope_space_id("x" * 100000) == "global_legacy"
    with pytest.raises(u.Utf16SliceContractError):
        u.build_request(["judge"], "global_legacy", {})
    with pytest.raises(u.Utf16SliceContractError):
        u.build_request("judge", {"api_key": SECRET}, {})
    with pytest.raises(u.Utf16SliceContractError):
        u.build_request("judge", "global_legacy", "bare")
    req = u.build_request(
        "judge", "global_legacy",
        {**_utf16_params(), "api_key": SECRET})
    assert SECRET not in repr(req)
    with pytest.raises(u.Utf16SliceContractError) as caught:
        u.unwrap_response("nope")
    assert SECRET not in str(caught.value)
    with pytest.raises(u.Utf16SliceContractError) as caught:
        u.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"x": SECRET}}})
    assert SECRET not in str(caught.value)


def test_html_envelope_shapes_fail_closed():
    from src.dual_engine import html_text_judgement as h

    with pytest.raises(h.HtmlTextContractError):
        h.build_request(["x"], "global_legacy", {})
    with pytest.raises(h.HtmlTextContractError):
        h.build_request(
            "html_text_judgement", {"api_key": SECRET}, {})
    with pytest.raises(h.HtmlTextContractError):
        h.build_request("html_text_judgement", "global_legacy", "bare")
    req = h.build_request(
        "html_text_judgement", "global_legacy",
        {"is_str": True, "api_key": SECRET})
    assert SECRET not in repr(req)
    with pytest.raises(h.HtmlTextContractError):
        h.unwrap_response(None)
    with pytest.raises(h.HtmlTextRefusalError) as caught:
        h.unwrap_response({"ok": False, "error": {
            "name": "HtmlTextCoreError", "reason": "space_mismatch",
            "message": {"x": SECRET},
            "params": {"api_key": SECRET}}})
    assert SECRET not in str(caught.value)
    assert SECRET not in repr(caught.value.params)


def test_transport_and_sidecar_do_not_echo_or_crash():
    from src.dual_engine import html_text_judgement as h
    from src.dual_engine import utf16_slice as u
    from src.dual_engine.computer import SidecarUnavailableError

    def boom(request):
        raise RuntimeError(f"boom {SECRET}")

    with pytest.raises(SidecarUnavailableError) as caught:
        u.Utf16SliceClient(boom).call(
            "judge", "global_legacy", _utf16_params())
    assert SECRET not in str(caught.value)
    with pytest.raises(SidecarUnavailableError) as caught:
        h.HtmlTextClient(boom).call(
            "html_text_judgement", "global_legacy", {"is_str": True})
    assert SECRET not in str(caught.value)

    class FakeSidecar:
        def __init__(self):
            self.calls = []

        def call(self, *args, **kwargs):
            self.calls.append((args, kwargs))
            return {"no_outcome": 1}

    fake = FakeSidecar()
    with pytest.raises(SidecarUnavailableError):
        u.sidecar_transport(fake)({
            "method": "judge", "space_id": "global_legacy",
            "params": _utf16_params()})
    garbage = FakeSidecar()
    with pytest.raises(Exception):
        u.sidecar_transport(garbage)({
            "method": ["x"], "space_id": {"api_key": SECRET},
            "params": "bare"})
    assert garbage.calls == []
    garbage_h = FakeSidecar()
    with pytest.raises(Exception):
        h.sidecar_transport(garbage_h)({
            "method": ["x"], "space_id": {"api_key": SECRET},
            "params": "bare"})
    assert garbage_h.calls == []


def test_utf16_verdict_backfill_judged(monkeypatch):
    from src.dual_engine import utf16_slice as u
    from src.integrations.openclaw import utf16_slice as caller

    def install(verdict):
        client = u.Utf16SliceClient(
            lambda req: {"ok": True, "result": verdict})
        monkeypatch.setattr(u, "default_client", lambda: client)

    for verdict in (
        {"action": "range", "from": -1, "to": 999, "api_key": SECRET},
        {"action": "range", "from": 0, "to": 999},
        {"action": "whole"},
        {"action": "garbage", "from": "x", "to": None},
        {"error": "unknown_code_xyz"},
        {"action": "range", "from": True, "to": 2},
    ):
        install(verdict)
        with pytest.raises(RuntimeError) as caught:
            caller.slice_utf16_safe("hello", 0, 2)
        assert SECRET not in str(caught.value)
    install({"action": "marker", "from": 0, "to": 999,
             "whole_prefix": "false", "cp_to": -1})
    with pytest.raises(RuntimeError):
        caller.truncate_with_marker(
            "hello world", 5, marker="...", reserve=3, trim_end=True)
    install({"action": "range", "from": 0, "to": 2})
    assert caller.slice_utf16_safe("hello", 0, 2) == "he"
    install({"action": "whole"})
    assert caller.truncate_utf16_safe("hello", 9) == "hello"


def test_html_verdict_backfill_judged(monkeypatch):
    from src.common import html_text as ht
    from src.dual_engine import html_text_judgement as h

    doc = ("<html><head><title>T</title></head>"
           "<body><p>hi</p></body></html>")

    def install(verdict):
        client = h.HtmlTextClient(
            lambda req: {"ok": True, "result": verdict})
        monkeypatch.setattr(h, "default_client", lambda: client)

    for verdict in (
        {"action": "ok", "title_pieces": [[-1]],
         "text_pieces": [[999]], "api_key": SECRET},
        {"action": "ok", "title_pieces": "bare",
         "text_pieces": [{"api_key": SECRET}]},
        {"action": "empty"},
        {"action": "garbage"},
        "notdict",
        {"action": "ok", "title_pieces": None,
         "text_pieces": [[True]]},
    ):
        install(verdict)
        with pytest.raises(Exception) as caught:
            ht.extract_html_text(doc)
        assert SECRET not in str(caught.value)
    install({"action": "empty"})
    assert ht.extract_html_text("   ").text == ""
