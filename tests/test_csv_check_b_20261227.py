"""csv-check 续批 b 守卫：双引擎 csv_guard 适配与 verdict 回填。"""
import pytest

import src.dual_engine.csv_guard_judgement as m
from src.dual_engine.computer import ComputerContractError
from src.common.csv_guard import csv_safe_cell

S = {"api_key": "SECRET"}


def test_envelope_and_build_judged():
    assert m.envelope_space_id(S) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id("s1") == "s1"
    for method, space, params in [
            (["x"], "s1", {}), ("evil" + str(S), "s1", {}),
            ("csv_guard_judgement", S, {}),
            ("csv_guard_judgement", "s1", "abc")]:
        with pytest.raises(ComputerContractError) as e:
            m.build_request(method, space, params)
        assert "SECRET" not in str(e.value)
    req = m.build_request("csv_guard_judgement", "s1", dict(S))
    assert req["params"] == {}


def test_unwrap_judged():
    with pytest.raises(m.CsvGuardContractError):
        m.unwrap_response("x")
    with pytest.raises(m.CsvGuardContractError) as e:
        m.unwrap_response({"ok": False, "error": {"name": S, "message": S}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(m.CsvGuardRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "CsvGuardCoreError", "reason": "bad",
            "message": "m", "params": dict(S)}})
    assert "SECRET" not in str(e.value.params)


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError("SECRET boom")
    with pytest.raises(Exception) as e:
        m.CsvGuardClient(boom).call("csv_guard_judgement", "s1", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(m.CsvGuardContractError):
        m.CsvGuardClient(lambda r: "x").call(
            "csv_guard_judgement", "s1", {})
    touched = []

    class Side:
        def call(self, *a, **k):
            touched.append(a)
            raise RuntimeError("SECRET side")
    with pytest.raises(Exception) as e:
        m.sidecar_transport(Side())(
            {"space_id": S, "method": "csv_guard_judgement", "params": S})
    assert not touched and "SECRET" not in str(e.value)

    class Bad:
        def call(self, *a, **k):
            return "x"
    with pytest.raises(Exception):
        m.sidecar_transport(Bad())(
            {"space_id": "s1", "method": "csv_guard_judgement",
             "params": {}})


def test_verdict_refill_judged(monkeypatch):
    for verdict, value in [
            ("x", "=cmd"),
            ({"action": "raise", "source": "nope"}, "=cmd"),
            ({"action": "raise", "source": "head_probe"}, "=cmd"),
            ({"action": "prefix_quote"}, 123),
            ({"action": "passthrough", "api_key": "SECRET"}, "=cmd"),
            ({"action": "evil"}, "=cmd")]:
        monkeypatch.setattr(m, "judge", lambda *a, **k: verdict)
        with pytest.raises(m.CsvGuardContractError):
            csv_safe_cell(value)
    monkeypatch.setattr(m, "judge", lambda *a, **k: {"action": "prefix_quote"})
    assert csv_safe_cell("=cmd") == "'=cmd"
    monkeypatch.setattr(m, "judge", lambda *a, **k: {"action": "passthrough"})
    assert csv_safe_cell("safe") == "safe"
    assert csv_safe_cell(123) == 123
