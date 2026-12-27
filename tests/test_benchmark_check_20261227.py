"""Benchmark-check residual: l10k benchmark contract fail-closed."""
import pytest

S = "SECRETXYZ"


def _mod():
    from src.dual_engine import l10k_benchmark as m
    return m


def test_envelope_space_judged():
    m = _mod()
    assert m.envelope_space_id({"k": S}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(None) == "global_legacy"
    assert m.envelope_space_id("space-1") == "space-1"


def test_build_request_judged():
    m = _mod()
    from src.dual_engine.computer import MissingSpaceError
    for bad_method in (["register"], S, None, 1):
        with pytest.raises(m.L10kBenchmarkContractError) as e:
            m.build_request(bad_method, "global_legacy", {})
        assert S not in str(e.value)
    with pytest.raises(m.L10kBenchmarkContractError):
        m.build_request("register", "global_legacy", "ab")
    req = m.build_request("register", "global_legacy",
                          {"api_key": S, "weight": 2.0})
    assert "api_key" not in req["params"] and S not in repr(req)
    for bad_space in ({"k": S}, "x" * 100000, "", None, "a b"):
        with pytest.raises(MissingSpaceError):
            m.build_request("register", bad_space, {})


def test_unwrap_judged():
    m = _mod()
    assert m.unwrap_response({"ok": True, "result": 3}) == 3
    for bad in ("x", None, {"ok": False, "error": "boom" + S},
                {"ok": False, "error": {"name": {"k": S},
                                         "message": {"k": S}}}):
        with pytest.raises(m.L10kBenchmarkContractError) as e:
            m.unwrap_response(bad)
        assert S not in str(e.value)
    with pytest.raises(m.L10kBenchmarkRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "L10kBenchmarkCoreError", "reason": "trivial",
            "message": "refused"}})
    assert e.value.reason == "trivial"


def test_client_exception_neutral():
    m = _mod()
    def boom(req):
        raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        m.L10kBenchmarkClient(boom).call("register", "global_legacy", {})
    assert S not in str(e.value)


def test_sidecar_garbage_zero_touch_and_neutral():
    m = _mod()
    touched = []
    class SC:
        @staticmethod
        def call(*a, **k):
            touched.append(a)
            return {"outcome": 1}
    tr = m.sidecar_transport(SC())
    for bad in ({"space_id": {"k": S}, "method": "register", "params": {}},
                {"space_id": "global_legacy", "method": ["x"], "params": {}},
                {"space_id": "global_legacy", "method": "register",
                 "params": "ab"},
                "junk", None):
        with pytest.raises(Exception) as e:
            tr(bad)
        assert S not in str(e.value)
    assert touched == []
    ok = tr({"space_id": "global_legacy", "method": "register",
             "params": {"api_key": S, "weight": 1}})
    assert ok == {"ok": True, "result": 1}
    assert S not in repr(touched)


def test_sidecar_outcome_and_exception_neutral():
    m = _mod()
    class SC2:
        @staticmethod
        def call(*a, **k):
            return "junk"
    with pytest.raises(Exception) as e:
        m.sidecar_transport(SC2())(
            {"space_id": "global_legacy", "method": "register", "params": {}})
    assert S not in str(e.value)
    class SC3:
        @staticmethod
        def call(*a, **k):
            raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        m.sidecar_transport(SC3())(
            {"space_id": "global_legacy", "method": "register", "params": {}})
    assert S not in str(e.value)
    class SC4:
        @staticmethod
        def call(*a, **k):
            raise RuntimeError(
                "L10kBenchmarkCoreError[trivial]: refused " + "x" * 5000)
    out = m.sidecar_transport(SC4())(
        {"space_id": "global_legacy", "method": "register", "params": {}})
    assert out["error"]["reason"] == "trivial"
    assert len(out["error"]["message"]) <= 2000
