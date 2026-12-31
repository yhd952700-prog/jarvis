"""Chat check c guards: chat-nav dual adapter + verdict backfill.

Residual surface: the dual-engine chat navigation adapter
(envelope/build/unwrap/client/sidecar) and the gateway caller
verdict backfill were unjudged -- a container space stringified
(secret included) into the IPC envelope, secret params rode
into the request, garbage responses/outcomes crashed, transport
exceptions echoed raw text, and a tampered verdict navigated
with no open intent / to a page that never hit. Garbage now
fails closed; only exact TS-emitted verdicts consistent with
the staged facts navigate. Chat store judgement (chat-check
20261226/20261227) and open-check text/pages are not redone.
Probes used fake secrets in temp dirs only.
"""
from __future__ import annotations

import pytest

from src.dual_engine import chat_nav as contract
from src.gateway import chat_nav as gateway

SECRET = "sk-FAKESECRET123"


class _EvilStr(str):
    def strip(self, *args):  # noqa: D102
        raise RuntimeError(SECRET)


def test_envelope_and_build_judge_garbage():
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"
    for garbage in ({"api_key": SECRET}, "x" * 100000, "a b",
                    _EvilStr("sp"), 123, None):
        assert contract.envelope_space_id(garbage) == "global_legacy"
        assert SECRET not in contract.envelope_space_id(garbage)
    built = contract.build_request(
        "resolve", "global_legacy",
        {"has_text": True, "api_key": SECRET,
         "nested": {"token": SECRET}})
    assert built["params"] == {"has_text": True, "nested": {}}
    for method, space, params in (
            (["resolve"], "global_legacy", {}),
            (SECRET, "global_legacy", {}),
            (_EvilStr("resolve"), "global_legacy", {}),
            ("resolve", {"api_key": SECRET}, {}),
            ("resolve", "x" * 100000, {}),
            ("resolve", "global_legacy", "abc"),
            ("resolve", "global_legacy", [{"api_key": SECRET}])):
        with pytest.raises(contract.ChatNavContractError) as caught:
            contract.build_request(method, space, params)
        assert SECRET not in str(caught.value)


def test_unwrap_and_client_fail_closed_neutral():
    assert contract.unwrap_response(
        {"ok": True, "result": {"matched": False}}) == {
            "matched": False}
    with pytest.raises(contract.ChatNavRefusalError) as caught:
        contract.unwrap_response({"ok": False, "error": {
            "name": "ChatNavCoreError", "reason": "space_mismatch",
            "message": SECRET, "params": {"api_key": SECRET}}})
    assert caught.value.reason == "space_mismatch"
    assert SECRET not in str(caught.value)
    assert SECRET not in str(caught.value.params)
    for response in (
            "garbage", None, {"ok": "false", "result": {}},
            {"ok": False, "error": {"name": {"api_key": SECRET},
                                     "message": {"token": SECRET}}},
            {"ok": False, "error": {
                "name": "ChatNavCoreError", "reason": SECRET,
                "message": SECRET}}):
        with pytest.raises(contract.ChatNavContractError) as caught:
            contract.unwrap_response(response)
        assert SECRET not in str(caught.value)

    def _boom(request):
        raise RuntimeError(SECRET)

    client = contract.ChatNavClient(_boom)
    with pytest.raises(contract.SidecarUnavailableError) as caught:
        client.call("resolve", "global_legacy", {})
    assert SECRET not in str(caught.value)
    garbage = contract.ChatNavClient(lambda request: "garbage")
    with pytest.raises(contract.ChatNavContractError):
        garbage.call("resolve", "global_legacy", {})
    seen = []
    ok = contract.ChatNavClient(
        lambda request: seen.append(request) or
        {"ok": True, "result": {"matched": False}})
    assert ok.call("resolve", {"api_key": SECRET},
                   {"api_key": SECRET}) == {"matched": False}
    assert seen[0]["space_id"] == "global_legacy"
    assert SECRET not in str(seen)


def test_sidecar_transport_judges_outcome_and_errors():
    calls = []

    def _sidecar(outcome=None, exc=None):
        class _S:
            def call(self, *args, **kwargs):
                calls.append((args, kwargs))
                if exc is not None:
                    raise exc
                return outcome
        return _S()

    request = {"space_id": "global_legacy", "method": "resolve",
               "params": {"has_text": True, "api_key": SECRET}}
    transport = contract.sidecar_transport(
        _sidecar({"outcome": {"matched": False}}))
    assert transport(request) == {
        "ok": True, "result": {"matched": False}}
    assert SECRET not in str(calls)
    for outcome in ("garbage", {}, {"outcome": None}, None):
        transport = contract.sidecar_transport(_sidecar(outcome))
        # A missing/garbage outcome envelope is unavailable,
        # never a KeyError/TypeError crash. A None outcome is
        # passed through for the caller verdict judgement.
        if outcome == {"outcome": None}:
            assert transport(request) == {"ok": True, "result": None}
        else:
            with pytest.raises(contract.SidecarUnavailableError):
                transport(request)
    refusal = RuntimeError(
        f"ChatNavCoreError[space_mismatch]: {SECRET}")
    transport = contract.sidecar_transport(_sidecar(exc=refusal))
    mapped = transport(request)
    assert mapped["error"]["reason"] == "space_mismatch"
    assert SECRET not in str(mapped)
    transport = contract.sidecar_transport(
        _sidecar(exc=RuntimeError(SECRET)))
    with pytest.raises(contract.SidecarUnavailableError) as caught:
        transport(request)
    assert SECRET not in str(caught.value)
    calls.clear()
    transport = contract.sidecar_transport(
        _sidecar({"outcome": {"matched": False}}))
    with pytest.raises(contract.SidecarUnavailableError):
        transport({"space_id": {"api_key": SECRET},
                   "method": "resolve", "params": {}})
    assert calls == []


def test_gateway_verdict_backfill_reconciles_facts(monkeypatch):
    def _judge(plan):
        monkeypatch.setattr(
            contract, "judge",
            lambda method, space, params: plan)

    _judge({"matched": True, "page_id": "ops", "page_index": 1})
    found = gateway.resolve_open_view("打开操作台")
    assert found == {"page_id": "ops", "hash": "#/p/ops",
                     "title": gateway.PAGES["ops"]["title"]}
    _judge({"matched": False, "page_id": None, "page_index": -1})
    assert gateway.resolve_open_view("随便聊聊") is None
    with pytest.raises(contract.ChatNavContractError):
        gateway.resolve_open_view("打开操作台")
    for plan in (
            # no open intent / no hit, yet navigates
            {"matched": True, "page_id": "settings",
             "page_index": 10},
            # wrong page for the staged hits
            {"matched": True, "page_id": "governance",
             "page_index": 17},
            # index wraps / mismatches page_id
            {"matched": True, "page_id": "governance",
             "page_index": -1},
            {"matched": True, "page_id": "ops",
             "page_index": True},
            # extra secret key rides
            {"matched": True, "page_id": "ops", "page_index": 1,
             "api_key": SECRET},
            {"matched": "false", "page_id": "ops",
             "page_index": 1},
            "garbage", None):
        _judge(plan)
        with pytest.raises(contract.ChatNavContractError) as caught:
            gateway.resolve_open_view("打开操作台")
        assert SECRET not in str(caught.value)
    # No-intent text with a navigating verdict also refuses.
    _judge({"matched": True, "page_id": "ops", "page_index": 1})
    with pytest.raises(contract.ChatNavContractError):
        gateway.resolve_open_view("随便聊聊")
