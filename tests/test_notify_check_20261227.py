"""Notify-check 2026-12-27 guards: dual-engine notify-shorten
adapter + notify_text verdict mapping fail closed on garbage."""
import pytest

from src.dual_engine import notify_shorten as n
from src.tasks import notify_text as nt

S = "SECRETXYZ"


def test_envelope_space_judged():
    assert n.envelope_space_id({"api_key": S}) == "global_legacy"
    assert n.envelope_space_id("x" * 100000) == "global_legacy"
    assert n.envelope_space_id(" space-1 ") == "space-1"
    assert n.envelope_space_id(None) == "global_legacy"


def test_build_request_judged():
    with pytest.raises(n.NotifyShortenContractError) as e:
        n.build_request(["shorten"], "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(n.NotifyShortenContractError) as e:
        n.build_request(S, "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(n.NotifyShortenContractError):
        n.build_request("shorten", "global_legacy", "abc")
    req = n.build_request("shorten", "global_legacy",
                          {"api_key": S, "classes": [0, 1],
                           "limit_kind": "int"})
    assert "api_key" not in req["params"]
    assert req["params"]["classes"] == [0, 1]
    with pytest.raises(Exception):
        n.build_request("shorten", {"api_key": S}, {})


def test_unwrap_judged():
    with pytest.raises(n.NotifyShortenContractError):
        n.unwrap_response("x")
    with pytest.raises(n.NotifyShortenContractError):
        n.unwrap_response({"ok": False, "error": "x"})
    with pytest.raises(n.NotifyShortenContractError) as e:
        n.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": [S]}})
    assert S not in str(e.value)
    with pytest.raises(n.NotifyShortenRefusalError) as e:
        n.unwrap_response({"ok": False, "error": {
            "name": "NotifyShortenCoreError", "reason": "bad_limit",
            "message": "refused", "params": {"api_key": S}}})
    assert e.value.reason == "bad_limit"
    assert S not in str(e.value)
    assert n.unwrap_response({"ok": True, "result": 3}) == 3


def test_transport_sidecar_fail_closed():
    def bad(req):
        raise RuntimeError("boom " + S)
    with pytest.raises(Exception) as e:
        n.NotifyShortenClient(bad).call("shorten", "global_legacy", {})
    assert S not in str(e.value)

    class Fake:
        touched = False

        def call(self, *a, **k):
            Fake.touched = True
            return {"outcome": 1}
    tr = n.sidecar_transport(Fake())
    with pytest.raises(Exception):
        tr({"space_id": {"api_key": S}, "method": "shorten",
            "params": {}})
    assert Fake.touched is False
    with pytest.raises(Exception):
        tr({"space_id": "global_legacy", "method": ["x"],
            "params": {}})
    assert Fake.touched is False

    class FakeBad:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(Exception) as e:
        n.sidecar_transport(FakeBad())(
            {"space_id": "global_legacy", "method": "shorten",
             "params": {}})
    assert S not in str(e.value)

    class FakeDown:
        def call(self, *a, **k):
            raise RuntimeError("down " + S)
    with pytest.raises(Exception) as e:
        n.sidecar_transport(FakeDown())(
            {"space_id": "global_legacy", "method": "shorten",
             "params": {}})
    assert S not in str(e.value)


def _fake_client(monkeypatch, verdict):
    class FakeClient:
        def call(self, *a, **k):
            return verdict
    monkeypatch.setattr(n, "default_client", lambda: FakeClient())


def test_shorten_text_verdict_judged(monkeypatch):
    for verdict in ({"units": [999]}, {"units": [-5]},
                    {"units": [True]}, {"units": "abc"},
                    {"units": [1.5]}, {"units": [0], "error": "weird"},
                    {"units": [0] * 100000}):
        _fake_client(monkeypatch, verdict)
        with pytest.raises(RuntimeError):
            nt.shorten_text("hello world", 5)
    _fake_client(monkeypatch, {"units": [0], "ellipsis": "false"})
    assert nt.shorten_text("hello world", 5) == "h"
    _fake_client(monkeypatch, {"units": [0, -1, 6], "ellipsis": True})
    assert nt.shorten_text("hello world", 5) == "h w…"
    _fake_client(monkeypatch, {"units": [0], "error": "limit_compare"})
    with pytest.raises(TypeError):
        nt.shorten_text("hello", "x")


def test_shorten_text_input_judged(monkeypatch):
    _fake_client(monkeypatch, {"units": [0, 1, 2]})
    with pytest.raises((TypeError, RuntimeError)) as e:
        nt.shorten_text({"api_key": S}, 5)
    assert S not in str(e.value)
    _fake_client(monkeypatch, {"units": []})
    assert nt.shorten_text(None, 5) == ""
