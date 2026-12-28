"""debug-check 20261227: debug residual shapes fail-closed."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

import src.dual_engine.tech_api_debug_judgement as api_contract
from src.common.log_value import judged_log_lines
from src.common.ops_value import judged_allowlist
from src.gateway.tech_ops_api import ApiDebugIn, DbQueryIn, LogAnalyzeIn
from src.tech_ops import api_debug

SECRET = "sk-debug-secret-123"


def _judge(method, envelope, facts):
    if method == "target_gate":
        return {"needs_dns": False}
    if method == "address_gate":
        return {"timeout_s": 5}
    if method == "result_gate":
        return {"body_take": min(facts["body_len"], 65536),
                "keep_header_indices": [],
                "body_truncated": facts["body_len"] > 65536}
    if method == "assertion_gate":
        return {"assertions": [], "assertions_passed": True}
    return {}


class _Resp:
    status_code = 200
    headers = {}
    content = b"{}"

    def json(self):
        return {}


@pytest.fixture()
def sent(monkeypatch):
    box = {}
    monkeypatch.setattr(api_contract, "judge", _judge)

    def fake_http(method, url, **kw):
        box.update(kw)
        return _Resp()

    monkeypatch.setattr(api_debug, "http_request", fake_http)
    return box


def test_request_body_shapes_judged(sent):
    deep = {}
    cur = deep
    for _ in range(200):
        cur["a"] = {}
        cur = cur["a"]
    for spec in (
            {"json": {"v": float("nan")}},
            {"json": deep},
            {"json": {"v": "y" * 300000}},
            {"json": {"a": 1}, "data": {"b": 2}},
            {"data": b"z" * 300000},
            {"data": {"k": {"nested": 1}}},
            {"data": object()},
    ):
        sent.clear()
        with pytest.raises(api_debug.ApiDebugError):
            api_debug.execute("sp", {"method": "POST",
                                     "url": "http://127.0.0.1/x",
                                     **spec})
        assert sent == {}
    # legit bodies still execute, secret-named keys preserved
    api_debug.execute("sp", {"method": "POST",
                             "url": "http://127.0.0.1/x",
                             "json": {"api_key": SECRET}})
    assert sent["json"] == {"api_key": SECRET}


def test_response_json_bounded_and_cleaned(monkeypatch):
    monkeypatch.setattr(api_contract, "judge", _judge)

    class Resp(_Resp):
        content = b"x" * 70000

        def json(self):
            return {"api_key": SECRET, "blob": "y" * 1000000}

    monkeypatch.setattr(api_debug, "http_request",
                        lambda m, u, **kw: Resp())
    out = api_debug.execute("sp", {"method": "GET",
                                   "url": "http://127.0.0.1/x"})
    assert out["body_truncated"] is True
    assert out["json"] is None  # truncated body: no full json leak

    class Resp2(_Resp):
        content = b"{}"

        def json(self):
            return {"api_key": SECRET, "ok": 1}

    monkeypatch.setattr(api_debug, "http_request",
                        lambda m, u, **kw: Resp2())
    out = api_debug.execute("sp", {"method": "GET",
                                   "url": "http://127.0.0.1/x"})
    assert SECRET not in str(out["json"])
    assert out["json"]["ok"] == 1


def test_garbage_response_neutral(monkeypatch):
    monkeypatch.setattr(api_contract, "judge", _judge)
    for resp in (None, object()):
        monkeypatch.setattr(api_debug, "http_request",
                            lambda m, u, _r=resp, **kw: _r)
        with pytest.raises(api_debug.ApiDebugError):
            api_debug.execute("sp", {"method": "GET",
                                     "url": "http://127.0.0.1/x"})


def test_allowlist_host_shapes():
    judged = judged_allowlist([
        "https://api.example.com", "api.example.com:8443",
        "*.example.com", "user@api.example.com",
        "API.EXAMPLE.COM.", "ok.example.com", "bad host",
        "-bad-.example.com", "a..b.com"])
    assert judged == frozenset(
        {"api.example.com", "ok.example.com"})


def test_gateway_models_bounded():
    with pytest.raises(ValidationError):
        LogAnalyzeIn(space_id="s" * 300, lines=[])
    with pytest.raises(ValidationError):
        LogAnalyzeIn(space_id="sp", lines=["x"] * 5001)
    with pytest.raises(ValidationError):
        LogAnalyzeIn(space_id="sp", lines=["x" * 20001])
    with pytest.raises(ValidationError):
        ApiDebugIn(space_id="sp", url="http://127.0.0.1/" + "a" * 9000)
    with pytest.raises(ValidationError):
        ApiDebugIn(space_id="sp", url="http://127.0.0.1/",
                   headers={str(i): "v" for i in range(101)})
    with pytest.raises(ValidationError):
        DbQueryIn(space_id="sp", db="x" * 300, sql="select 1")
    with pytest.raises(ValidationError):
        DbQueryIn(space_id="sp", db="x", sql="select " + "1," * 20000)
    with pytest.raises(ValidationError):
        DbQueryIn(space_id="sp", db="x", sql="select 1",
                  max_rows=True)
    # legit still parses
    assert DbQueryIn(space_id="sp", db="x", sql="select 1",
                     max_rows=3).max_rows == 3


def test_log_lines_materialisation_bounded():
    def gen():
        for i in range(100000):
            yield f"line {i}"

    out = judged_log_lines(gen())
    assert out is not None and len(out) <= 5001
