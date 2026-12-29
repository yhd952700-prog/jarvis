"""dedupe-check 20261227 guards: code-graph dedupe verdict
backfill + dual-engine adapter shapes fail-closed."""
import pytest

from src.ai import code_graph
from src.dual_engine import code_graph_judgement as cg

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    assert cg.envelope_space_id(SECRET) == "global_legacy"
    assert cg.envelope_space_id("x" * 100000) == "global_legacy"
    assert code_graph._envelope(SECRET) == "global_legacy"
    with pytest.raises(cg.CodeGraphContractError):
        cg.build_request(["x"], "s1", {})
    with pytest.raises(cg.CodeGraphContractError) as exc:
        cg.build_request("evilSECRET", "s1", {})
    assert "evilSECRET" not in str(exc.value)
    with pytest.raises(cg.CodeGraphContractError):
        cg.build_request("space_gate", "s1", "abc")
    req = cg.build_request("space_gate", "s1",
                           {"api_key": "SECRET123", "ok": 1})
    assert req["params"] == {"ok": 1}
    with pytest.raises(Exception):
        cg.build_request("space_gate", SECRET, {})


def test_unwrap_client_sidecar_judged():
    with pytest.raises(cg.CodeGraphContractError):
        cg.unwrap_response("x")
    with pytest.raises(cg.CodeGraphContractError) as exc:
        cg.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(cg.CodeGraphRefusalError) as exc:
        cg.unwrap_response({"ok": False, "error": {
            "name": "CodeGraphCoreError", "reason": "r",
            "message": "m", "params": {"api_key": "SECRET123"}}})
    assert "SECRET123" not in repr(exc.value.params)

    def boom(request):
        raise RuntimeError("SECRET123")

    with pytest.raises(Exception) as exc:
        cg.CodeGraphClient(boom).call("space_gate", "s1", {})
    assert "SECRET123" not in str(exc.value)

    touched = []

    class Fake:
        def call(self, *args, **kwargs):
            touched.append(args)
            return "x"

    transport = cg.sidecar_transport(Fake())
    with pytest.raises(Exception):
        transport({"space_id": SECRET, "method": "space_gate",
                   "params": {}})
    assert touched == []
    with pytest.raises(Exception):
        transport({"space_id": "s1", "method": "space_gate",
                   "params": {}})


def test_verdict_backfill_judged(monkeypatch):
    rows = [{"index": 0, "id_code": 0, "error": None},
            {"index": 1, "id_code": 1, "error": None}]
    facts = {"nodes_error": None, "rows": rows}
    good = {"error": None, "code": None, "indices": [0, 1]}
    assert code_graph._raise_verdict(
        good, {}, {}, "nodes_dedupe", facts) == [0, 1]
    for bad in (
            "x", {"error": "nope", "code": None},
            {"error": None, "code": SECRET},
            {"error": None, "code": None, "indices": [-1]},
            {"error": None, "code": None, "indices": [True]},
            {"error": None, "code": None, "indices": [0, 0]},
            {"error": None, "code": None, "indices": [2]},
            {"error": None, "code": None, "indices": "01"},
            {"error": None, "code": None, "indices": [0],
             "api_key": "SECRET123"},
    ):
        with pytest.raises(code_graph.CodeGraphError):
            code_graph._raise_verdict(
                bad, {}, {}, "nodes_dedupe", facts)


def test_status_and_outcome_verdict_judged():
    facts = {"built": True, "is_file": True,
             "nodes_len": 3, "links_len": 2}
    good = {"error": None, "code": None, "include_counts": True,
            "nodes": 3, "links": 2}
    assert code_graph._raise_verdict(
        good, {}, {}, "status_finalize", facts) == good
    for bad in (
            {"error": None, "code": None,
             "include_counts": "false", "nodes": 3, "links": 2},
            {"error": None, "code": None, "include_counts": True,
             "nodes": 999, "links": 2},
            {"error": None, "code": None, "include_counts": True,
             "nodes": True, "links": 2},
    ):
        with pytest.raises(code_graph.CodeGraphError):
            code_graph._raise_verdict(
                bad, {}, {}, "status_finalize", facts)
    with pytest.raises(code_graph.CodeGraphError):
        code_graph._raise_verdict(
            {"error": None, "code": None, "outcome": "evil"},
            {}, {}, "build_outcome", {})
    assert code_graph._raise_verdict(
        {"error": None, "code": None, "outcome": "success"},
        {}, {}, "build_outcome", {})["outcome"] == "success"


def test_error_and_code_verdict_judged():
    err = RuntimeError("boom")
    with pytest.raises(RuntimeError):
        code_graph._raise_verdict(
            {"error": "space_error", "code": None},
            {"space_error": err}, {}, "space_gate",
            {"space_error": "space_error",
             "space_nonempty": False})
    with pytest.raises(code_graph.CodeGraphError):
        code_graph._raise_verdict(
            {"error": None, "code": "space_required"}, {},
            {"space_required": "space_id required"},
            "space_gate",
            {"space_error": None, "space_nonempty": True})
