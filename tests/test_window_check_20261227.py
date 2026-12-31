"""window-check 2026-12-27: window-family contract adapters fail closed."""
import importlib
import inspect
import re

import pytest

MODS = [
    "windowing_judgement", "window_icon_judgement",
    "no_window_flags_judgement",
]
SECRET = "SECRETXYZ"


def load(name):
    return importlib.import_module(f"src.dual_engine.{name}")


@pytest.mark.parametrize("name", MODS)
def test_envelope_and_build_judged(name):
    m = load(name)
    method = sorted(m.METHODS)[0]
    if hasattr(m, "envelope_space_id"):
        assert m.envelope_space_id({"api_key": SECRET}) == "global_legacy"
        assert m.envelope_space_id("s" * 100000) == "global_legacy"
        assert m.envelope_space_id("space-1") == "space-1"
    for bad_method in (["x"], "nope" + SECRET, None, 42):
        with pytest.raises(Exception) as ei:
            m.build_request(bad_method, "global_legacy", {})
        assert SECRET not in str(ei.value)
    with pytest.raises(Exception):
        m.build_request(method, "global_legacy", "abc")
    with pytest.raises(Exception):
        m.build_request(method, {"api_key": SECRET}, {})
    with pytest.raises(Exception):
        m.build_request(method, "s" * 100000, {})
    req = m.build_request(
        method, "global_legacy", {"api_key": SECRET, "x": 1})
    assert req == {"method": method, "space_id": "global_legacy",
                   "params": {"x": 1}}


@pytest.mark.parametrize("name", MODS)
def test_unwrap_judged(name):
    m = load(name)
    assert m.unwrap_response({"ok": True, "result": {"v": 1}}) == {"v": 1}
    for bad in (["x"], None, "x",
                {"ok": False, "error": {"name": {"k": SECRET},
                                        "message": [SECRET]}},
                {"ok": False, "error": ["x"]}):
        with pytest.raises(Exception) as ei:
            m.unwrap_response(bad)
        assert SECRET not in str(ei.value)
    src = inspect.getsource(m.unwrap_response)
    err_name = re.search(r'"(\w+CoreError)"', src).group(1)
    with pytest.raises(Exception) as ei:
        m.unwrap_response({"ok": False, "error": {
            "name": err_name, "reason": "bad_input",
            "message": "nope", "params": {"api_key": SECRET, "x": 2}}})
    assert getattr(ei.value, "reason", None) == "bad_input"
    assert SECRET not in str(getattr(ei.value, "params", {}))


@pytest.mark.parametrize("name", MODS)
def test_sidecar_and_client_judged(name):
    m = load(name)
    method = sorted(m.METHODS)[0]
    calls = []

    class Sidecar:
        def call(self, *a, **k):
            calls.append(a)
            return ["x"]

    transport = m.sidecar_transport(Sidecar())
    with pytest.raises(Exception) as ei:
        transport({"space_id": {"api_key": SECRET},
                   "method": method, "params": {"api_key": SECRET}})
    assert calls == [] and SECRET not in str(ei.value)
    with pytest.raises(Exception):
        transport(["x"])
    assert calls == []
    with pytest.raises(Exception):
        transport({"space_id": "global_legacy",
                   "method": method, "params": {}})

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("boom " + SECRET)

    with pytest.raises(Exception) as ei:
        m.sidecar_transport(Boom())(
            {"space_id": "global_legacy", "method": method, "params": {}})
    assert SECRET not in str(ei.value)

    client_cls = [getattr(m, c) for c in dir(m)
                  if c.endswith("Client") and c[0].isupper()][0]

    def bad_transport(request):
        raise RuntimeError("boom " + SECRET)

    with pytest.raises(Exception) as ei:
        client_cls(bad_transport).call(method, "global_legacy", {})
    assert SECRET not in str(ei.value)
    with pytest.raises(Exception):
        client_cls(lambda r: {"ok": True, "result": {}}).call(
            method, "global_legacy", "abc")
    # judge bare-string params judged, never dict() crash/char-split
    with pytest.raises(Exception) as ei:
        if name == "windowing_judgement":
            m.judge(method, "global_legacy", "abc")
        else:
            m.judge(method, "abc")
    assert SECRET not in str(ei.value)


def test_windowing_verdict_shapes_judged(monkeypatch):
    import src.dual_engine.windowing_judgement as w
    from src.common.windowing import WindowingError, sliding_windows

    def client_returning(verdict):
        return type("C", (), {"call": lambda s, *a: verdict})()

    monkeypatch.setattr(
        w, "default_client", lambda: client_returning(["x"]))
    with pytest.raises(Exception) as ei:
        sliding_windows([1, 2], 2)
    assert not isinstance(ei.value, AttributeError)

    monkeypatch.setattr(
        w, "default_client",
        lambda: client_returning({"action": {"k": SECRET}}))
    with pytest.raises(Exception) as ei:
        sliding_windows([1, 2], 2)
    assert SECRET not in str(ei.value)

    monkeypatch.setattr(
        w, "default_client",
        lambda: client_returning({"action": "raise_size"}))
    with pytest.raises(WindowingError) as ei:
        sliding_windows([1], {"api_key": SECRET})
    assert SECRET not in str(ei.value)
