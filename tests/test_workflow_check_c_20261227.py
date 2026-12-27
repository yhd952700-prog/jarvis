"""Workflow check c guards: gateway presentation, piece adapter, durable ids."""
import pytest

SECRET = {"secret": "TOPSECRET"}


def test_gateway_summaries_clean_garbage_rows():
    from src.gateway.workflow import _definition_summary, _run_summary
    item = _definition_summary({
        "def_id": "d1", "version": SECRET, "enabled": "false",
        "definition": {"nodes": [{"type": "start"}, "junk",
                                  {"type": SECRET}, {"type": "x" * 5000}],
                       "edges": 5, "triggers": "junk",
                       "variables": [SECRET], "schema_version": SECRET,
                       "space_id": SECRET}})
    assert item["version"] == 1 and item["schema_version"] == 1
    assert item["space_id"] == "" and item["node_count"] == 3
    assert item["node_types"] == ["start"] and item["edge_count"] == 0
    assert item["triggers"] == [] and item["variables"] == {}
    assert "TOPSECRET" not in repr(item)
    bad = _definition_summary({"def_id": "d2", "definition": ["x"]})
    assert bad["node_count"] == 0 and bad["nodes"] == []
    run = _run_summary({"run_id": "r1", "definition": ["x"],
                        "inputs": [SECRET], "trigger_payload": "junk",
                        "name": SECRET, "space_id": SECRET})
    assert run["node_count"] == 0 and run["inputs"] == {}
    assert run["trigger_payload"] == {} and "TOPSECRET" not in repr(run)


def test_gateway_http_and_space_claim_judged():
    from fastapi import HTTPException
    from src.gateway.workflow import _claim_space, _definition_space_id, _http_from

    class Garbage(Exception):
        status_code = "banana"
        code = SECRET
        detail = "leak TOPSECRET"

    exc = _http_from(Garbage())
    assert exc.status_code == 500
    assert exc.detail["code"] == "workflow_failed"
    assert "TOPSECRET" not in repr(exc.detail)

    class Huge(Exception):
        status_code = 99999
        code = "x" * 10000

    assert _http_from(Huge()).status_code == 500
    with pytest.raises(HTTPException):
        _claim_space(None, {"space_id": SECRET})
    with pytest.raises(HTTPException):
        _claim_space(None, {"space_id": "x" * 100000})
    assert _claim_space(None, {"space_id": " sp1 "}) == "sp1"
    assert _definition_space_id({"definition": ["x"]}) == ""
    assert _definition_space_id({"definition": {"space_id": SECRET}}) == ""


def test_piece_adapter_entry_shapes_judged():
    from src.integrations.activepieces.adapter import (
        ActivepiecesPolicyError, _check_headers, _check_target,
        runtime_available)
    for bad in (["a"], {"X-A": SECRET}, {("a",): "v"},
                {"X-A": "x" * 100000}, {"Authorization": "Bearer x"}):
        with pytest.raises(ActivepiecesPolicyError):
            _check_headers(bad)
    assert _check_headers({"X-A": "1"}) == {"X-A": "1"}
    for bad in (SECRET, "http://127.0.0.1/" + "x" * 100000,
                "http://user:pass@127.0.0.1/"):
        with pytest.raises(ActivepiecesPolicyError):
            _check_target(bad)
    assert _check_target("http://127.0.0.1:8080/x") == "127.0.0.1"
    assert runtime_available(SECRET) is False
    assert runtime_available("") is False


def test_piece_execute_garbage_never_reaches_authorize():
    from types import SimpleNamespace
    from src.integrations.activepieces.adapter import (
        ActivepiecesDenied, ActivepiecesPolicyError, execute_http_request)
    ctx = SimpleNamespace(principal_id="alice", space_id="sp1", role="owner")
    calls = []
    service = SimpleNamespace(
        center=SimpleNamespace(record_audit=lambda *a, **k: None),
        get_account=lambda aid: calls.append(aid) or None)
    for kwargs in ({"method": SECRET, "url": "http://127.0.0.1/"},
                   {"method": "GET", "url": SECRET},
                   {"method": "GET", "url": "http://127.0.0.1/",
                    "timeout_s": "banana"},
                   {"method": "GET", "url": "http://127.0.0.1/",
                    "query_params": [SECRET]}):
        with pytest.raises((ActivepiecesDenied, ActivepiecesPolicyError)):
            execute_http_request(service, "acc", ctx, store=None,
                                 agent_id="bot", **kwargs)
    assert calls == []
    with pytest.raises((ActivepiecesDenied, ActivepiecesPolicyError)):
        execute_http_request(service, SECRET, ctx, store=None,
                             agent_id=SECRET, method="GET",
                             url="http://127.0.0.1/")
    assert calls == []


def test_durable_segment_and_id_echo_judged():
    from src.workflow.durable import (
        DurableSpaceError, assert_workflow_belongs, segment_workflow_id,
        workflow_id_for)
    assert segment_workflow_id("sp", "run", 2).endswith(":seg2")
    for bad in ("banana", True, 1.9, -1, 10 ** 30, float("nan")):
        with pytest.raises(DurableSpaceError):
            segment_workflow_id("sp", "run", bad)
    for fn in (lambda: workflow_id_for(SECRET, "run"),
               lambda: assert_workflow_belongs("jarvis-wf-v1:sp:run", SECRET),
               lambda: assert_workflow_belongs(SECRET, "sp")):
        with pytest.raises(DurableSpaceError) as caught:
            fn()
        assert "TOPSECRET" not in str(caught.value)
