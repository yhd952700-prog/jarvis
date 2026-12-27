"""shell-check-d guards: shell_cli dual-engine adapter shapes."""
import pytest

from src.dual_engine import shell_cli_judgement as m
from src.dual_engine.computer import MissingSpaceError

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    assert m.envelope_space_id(SECRET) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id("space-1") == "space-1"
    with pytest.raises(m.ShellCliContractError) as e:
        m.build_request(["help"], "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(m.ShellCliContractError) as e:
        m.build_request("evilSECRET", "global_legacy", {})
    assert "evilSECRET" not in str(e.value)
    with pytest.raises(m.ShellCliContractError):
        m.build_request("help", "global_legacy", "abc")
    req = m.build_request("help", "global_legacy", dict(SECRET, a=1))
    assert req["params"] == {"a": 1}
    req = m.build_request("help", "global_legacy",
                          {"entries": [{"name_token": 2,
                                        "cat_token": 1}]})
    assert req["params"]["entries"] == [
        {"name_token": 2, "cat_token": 1}]
    with pytest.raises(MissingSpaceError):
        m.build_request("help", "x" * 100000, {})
    with pytest.raises(MissingSpaceError):
        m.build_request("help", SECRET, {})


def test_unwrap_judged():
    with pytest.raises(m.ShellCliContractError):
        m.unwrap_response("junk")
    with pytest.raises(m.ShellCliContractError) as e:
        m.unwrap_response({"ok": False,
                           "error": {"name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(e.value)
    with pytest.raises(m.ShellCliRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "ShellCliCoreError", "reason": "nope",
            "message": "refused", "params": dict(SECRET, b=2)}})
    assert e.value.reason == "nope"
    assert e.value.params == {"b": 2}
    assert m.unwrap_response({"ok": True, "result": 3}) == 3


def test_transport_no_echo():
    def boom(request):
        raise RuntimeError("SECRET123 boom")
    with pytest.raises(Exception) as e:
        m.ShellCliClient(boom).call("help", "global_legacy", {})
    assert "SECRET123" not in str(e.value)
    assert "RuntimeError" in str(e.value)


def test_sidecar_garbage_zero_touch_and_outcome():
    calls = []

    class SC:
        def call(self, *a, **k):
            calls.append(1)
            return {"outcome": 1}

    t = m.sidecar_transport(SC())
    for req in ({"space_id": SECRET, "method": "help", "params": {}},
                {"space_id": "global_legacy", "method": ["help"],
                 "params": {}},
                {"space_id": "global_legacy", "method": "help",
                 "params": "abc"},
                "junk"):
        with pytest.raises(Exception):
            t(req)
    assert calls == []
    ok = t({"space_id": "global_legacy", "method": "help",
            "params": dict(SECRET, a=1)})
    assert ok == {"ok": True, "result": 1}

    class Bad:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(Exception) as e:
        m.sidecar_transport(Bad())(
            {"space_id": "global_legacy", "method": "help",
             "params": {}})
    assert "malformed" in str(e.value)

    class Refuse:
        def call(self, *a, **k):
            raise RuntimeError("ShellCliCoreError[nope]: refused")

    out = m.sidecar_transport(Refuse())(
        {"space_id": "global_legacy", "method": "help", "params": {}})
    assert out["error"]["reason"] == "nope"

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("SECRET123 boom")

    with pytest.raises(Exception) as e:
        m.sidecar_transport(Boom())(
            {"space_id": "global_legacy", "method": "help",
             "params": {}})
    assert "SECRET123" not in str(e.value)


def test_judge_bare_params_fail_closed():
    with pytest.raises(m.ShellCliContractError):
        m.judge("help", "abc")
