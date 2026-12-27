import pytest
from src.dual_engine.pagination_judgement import (
    PaginationClient, PaginationContractError, PaginationRefusalError,
    build_request, envelope_space_id, sidecar_transport, unwrap_response)
S = "SECRETXYZ"

def test_space_judged():
    assert envelope_space_id({"k": S}) == "global_legacy"
    assert envelope_space_id("x" * 100000) == "global_legacy"
    assert envelope_space_id(" space-1 ") == "space-1"

def test_build_judged():
    for bad in (["x"], "evil" + S):
        with pytest.raises(PaginationContractError) as e:
            build_request(bad, "global_legacy", {})
        assert S not in str(e.value)
    with pytest.raises(PaginationContractError):
        build_request("clamp_limit", "global_legacy", "abc")
    r = build_request("clamp_limit", "global_legacy", {"api_key": S, "limit": {"kind": "value", "value": "5"}})
    assert S not in str(r)

def test_unwrap_judged():
    with pytest.raises(PaginationContractError):
        unwrap_response("junk")
    with pytest.raises(PaginationContractError) as e:
        unwrap_response({"ok": False, "error": {"name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(PaginationRefusalError) as e:
        unwrap_response({"ok": False, "error": {"name": "PaginationCoreError", "reason": "r", "message": "m", "params": {"api_key": S}}})
    assert S not in str(e.value.params)

def test_transport_no_echo():
    def boom(req): raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        PaginationClient(boom).call("clamp_limit", "global_legacy", {})
    assert S not in str(e.value)
    class SC:
        def call(self, *a, **k): return "junk"
    with pytest.raises(Exception):
        sidecar_transport(SC())({"space_id": "global_legacy", "method": "clamp_limit", "params": {}})
    class SC2:
        def call(self, *a, **k): raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        sidecar_transport(SC2())({"space_id": "global_legacy", "method": "clamp_limit", "params": {}})
    assert S not in str(e.value)

def test_paginate_shapes(monkeypatch):
    import src.common.pagination as p
    with pytest.raises((TypeError, ValueError, RuntimeError)):
        p.paginate("abc")
    with pytest.raises((TypeError, ValueError, RuntimeError)):
        p.paginate(None)
    monkeypatch.setattr(p, "_judge", lambda m, params: {
        "page_start": "0", "page_len": "1", "total": "1", "limit": "1",
        "offset": "0", "has_more": False, "next_offset": None,
        "truncated": "false"})
    with pytest.raises(RuntimeError) as e:
        p.paginate([1])
    assert S not in str(e.value)
