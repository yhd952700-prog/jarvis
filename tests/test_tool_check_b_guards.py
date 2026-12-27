"""tool-check-b guards: dual tool judgement adapters fail closed."""
from __future__ import annotations

import importlib

import pytest

MODULES = [
    "datetime_tool_judgement", "deep_research_tool_judgement",
    "file_tool_judgement", "media_tool_judgement",
    "plugin_tool_judgement", "research_tool_judgement",
    "builtin_wrapper_judgement",
]


def _mod(name):
    return importlib.import_module(f"src.dual_engine.{name}")


def _client_cls(m):
    return next(v for k, v in vars(m).items() if k.endswith("Client"))


@pytest.mark.parametrize("name", MODULES)
def test_envelope_and_build_judged(name):
    m = _mod(name)
    method = next(iter(m.METHODS))
    assert m.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id("s1") == "s1"
    with pytest.raises(Exception) as ei:
        m.build_request(["x"], "s1", {})
    assert "SECRET" not in str(ei.value)
    with pytest.raises(Exception):
        m.build_request("nope", "s1", {})
    with pytest.raises(Exception):
        m.build_request(method, "s1", "abc")
    req = m.build_request(method, "s1", {"api_key": "SECRET", "phase": "x"})
    assert req["params"] == {"phase": "x"}


@pytest.mark.parametrize("name", MODULES)
def test_unwrap_and_transport_no_echo(name):
    m = _mod(name)
    method = next(iter(m.METHODS))
    for resp in ["junk", {"ok": False, "error": "junk"},
                 {"ok": False, "error": {"name": {"x": "SECRET"},
                                         "message": ["SECRET"]}}]:
        with pytest.raises(Exception) as ei:
            m.unwrap_response(resp)
        assert "SECRET" not in str(ei.value)
    assert m.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}

    def boom(req):
        raise RuntimeError("SECRET-leak")

    with pytest.raises(Exception) as ei:
        _client_cls(m)(boom).call(method, "s1", {})
    assert "SECRET" not in str(ei.value)


@pytest.mark.parametrize("name", MODULES)
def test_sidecar_garbage_never_reaches(name):
    m = _mod(name)
    method = next(iter(m.METHODS))
    seen = []

    class SC:
        def call(self, *a, **k):
            seen.append(a)
            return "junk"

    with pytest.raises(Exception) as ei:
        m.sidecar_transport(SC())(
            {"space_id": {"api_key": "SECRET"}, "method": method,
             "params": {}})
    assert seen == []
    assert "SECRET" not in str(ei.value)
    # malformed outcome fail-closed, no crash
    with pytest.raises(Exception):
        m.sidecar_transport(SC())(
            {"space_id": "s1", "method": method, "params": {}})


@pytest.mark.parametrize("name", MODULES)
def test_judge_params_judged(name, monkeypatch):
    m = _mod(name)
    method = next(iter(m.METHODS))
    seen = {}

    class FakeClient:
        def call(self, method_, space, params):
            seen.update(method=method_, space=space, params=params)
            return {"ok": 1}

    monkeypatch.setattr(m, "default_client", lambda: FakeClient())
    assert m.judge(method, {"api_key": "SECRET", "phase": "x"}) == {"ok": 1}
    assert seen["params"] == {"phase": "x"}
    with pytest.raises(Exception):
        m.judge(method, "abc")
