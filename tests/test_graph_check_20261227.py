"""graph-check 20261227: graph-summary adapter + verdict
backfill judged fail-closed (graph_value sole authority)."""
from __future__ import annotations

import pytest

from src.dual_engine import graph_summary_judgement as g
from src.intelligence import graph_summary_memory as m
from src.intelligence._common import IntelError

SECRET = {"api_key": "SECRETXYZ"}


def test_envelope_and_build_judged():
    assert g.envelope_space_id(SECRET) == "global_legacy"
    assert g.envelope_space_id("x" * 100000) == "global_legacy"
    assert g.envelope_space_id(" s1 ") == "s1"
    with pytest.raises(g.GraphSummaryContractError) as exc:
        g.build_request(["x"], "s1", {})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(g.GraphSummaryContractError) as exc:
        g.build_request("evilSECRET", "s1", {})
    assert "evilSECRET" not in str(exc.value)
    with pytest.raises(g.GraphSummaryContractError):
        g.build_request("graph_summary", "s1", "abc")
    req = g.build_request("graph_summary", "s1", dict(SECRET))
    assert req["params"] == {}
    with pytest.raises(Exception):
        g.build_request("graph_summary", SECRET, {})


def test_unwrap_judged():
    with pytest.raises(g.GraphSummaryContractError):
        g.unwrap_response(["x"])
    with pytest.raises(g.GraphSummaryContractError) as exc:
        g.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET}})
    assert "SECRETXYZ" not in str(exc.value)
    with pytest.raises(g.GraphSummaryRefusalError) as exc:
        g.unwrap_response({"ok": False, "error": {
            "name": "GraphSummaryCoreError", "reason": "bad_facts",
            "message": "m", "params": dict(SECRET)}})
    assert exc.value.params == {}
    assert g.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError("SECRETXYZ transport")
    with pytest.raises(g.SidecarUnavailableError) as exc:
        g.GraphSummaryClient(boom).call("graph_summary", "s1", {})
    assert "SECRETXYZ" not in str(exc.value)

    touched = []

    class Fake:
        def call(self, *a, **k):
            touched.append(a)
            return {"outcome": {"action": "space_ok"}}
    transport = g.sidecar_transport(Fake())
    with pytest.raises(g.SidecarUnavailableError):
        transport({"space_id": SECRET, "method": "graph_summary",
                   "params": dict(SECRET)})
    assert touched == []

    class BadOutcome:
        def call(self, *a, **k):
            return ["notdict"]
    with pytest.raises(g.SidecarUnavailableError):
        g.sidecar_transport(BadOutcome())(
            {"space_id": "s1", "method": "graph_summary", "params": {}})

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("SECRETXYZ sidecar")
    with pytest.raises(g.SidecarUnavailableError) as exc:
        g.sidecar_transport(Boom())(
            {"space_id": "s1", "method": "graph_summary", "params": {}})
    assert "SECRETXYZ" not in str(exc.value)


def _fake(monkeypatch, verdicts):
    it = iter(verdicts)
    monkeypatch.setattr(m, "_judge_raw", lambda env, p: next(it),
                        raising=False)
    # also patch judge used inside _judge if not split yet
    import src.dual_engine.graph_summary_judgement as gj
    monkeypatch.setattr(gj, "judge", lambda meth, env, p: next(it),
                        raising=False)


TRIPLE = [{"subject": "a", "predicate": "b", "object": "c",
           "valid_from": "2026-01-01T00:00:00Z"}]


def test_verdict_field_index_and_active_judged(monkeypatch):
    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "at_ok"},
                        {"action": "refuse_field", "field_index": -1}])
    with pytest.raises(IntelError) as exc:
        m.graph_path_check("s1", triples=TRIPLE,
                           at_time="2026-06-01T00:00:00Z")
    assert "valid_from required" not in str(exc.value)

    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "at_ok"},
                        {"action": "graph", "active": [-1],
                         "expired": [], "dropped_cross_space": 999}])
    with pytest.raises(IntelError):
        m.graph_path_check("s1", triples=TRIPLE,
                           at_time="2026-06-01T00:00:00Z")


def test_verdict_nondict_and_plan_judged(monkeypatch):
    _fake(monkeypatch, [["x"]])
    with pytest.raises(IntelError):
        m.graph_path_check("s1", triples=[],
                           at_time="2026-06-01T00:00:00Z")

    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "now_ok"},
                        {"action": "plan",
                         "duplicate_groups": [[-1, 0]],
                         "expired": [-1],
                         "dropped_cross_space": "false"}])
    with pytest.raises(IntelError):
        m.memory_consolidation_plan(
            "s1", entries=[{"id": "e1", "text": "hello"},
                           {"id": "e2", "text": "hello"}])


def test_verdict_true_shape_kept(monkeypatch):
    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "at_ok"},
                        {"action": "graph", "active": [0],
                         "expired": [], "dropped_cross_space": 0}])
    out = m.graph_path_check("s1", triples=TRIPLE,
                             at_time="2026-06-01T00:00:00Z")
    assert out["active"][0]["subject"] == "a"
    assert out["dropped_cross_space"] == 0
