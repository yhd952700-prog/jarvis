"""graph-check-d 20261228 guards: shadow Space second
identity, strict/clean graph document, verdict facts
consistency, evil containers, secret/shadow text."""
from __future__ import annotations

import json

import pytest

from src.ai import code_graph as cg
from src.common.graph_value import (
    graph_verdict_or_none as G,
    judged_graph_document,
    judged_graph_space,
    summary_verdict_or_none as S,
)
from src.intelligence import graph_summary_memory as gs
from src.intelligence._common import IntelError

SEC = "sk-" + "A" * 24


def test_space_canonical_one_identity():
    assert judged_graph_space(" alice ") == "alice"
    assert judged_graph_space("ＡＬＩＣＥ") == "ALICE"
    assert judged_graph_space("alice/bob") is None
    assert judged_graph_space("global_legacy") is None
    assert judged_graph_space("agent:alice") is None
    assert judged_graph_space("café") == "café"
    # padded/fullwidth spellings address the one directory
    assert cg._dir_for(" alice ") == cg._dir_for("alice")
    assert cg._dir_for("ＡＬＩＣＥ") == cg._dir_for("ALICE")


def test_document_strict_and_clean(tmp_path):
    doc = judged_graph_document({"nodes": [
        {"id": "a", "label": "Alpha", "api_key": SEC,
         "nested": {"token": SEC}, "score": float("nan")}],
        "links": [{"source": "a", "target": "a",
                   "relation": "calls", "secret": SEC}],
        "top_secret": SEC})
    assert doc["nodes"][0]["label"] == "Alpha"
    assert "api_key" not in doc["nodes"][0]
    assert "nested" not in doc["nodes"][0] or \
        "token" not in doc["nodes"][0].get("nested", {})
    assert doc["nodes"][0].get("score") is None
    assert "secret" not in doc["links"][0]
    assert "top_secret" not in doc
    assert judged_graph_document({"nodes": "abc"}) is None
    assert judged_graph_document([1, 2]) is None
    assert judged_graph_document({"nodes": ["x"]}) is None
    gp = tmp_path / "graph.json"
    gp.write_text('{"nodes":[],"nodes":[{"id":"b"}]}')
    with pytest.raises(cg.CodeGraphError):
        cg._read_graph_file(gp)
    gp.write_text('{"nodes":[{"id":"a","score":NaN}]}')
    with pytest.raises(cg.CodeGraphError):
        cg._read_graph_file(gp)
    outside = tmp_path / "outside.json"
    outside.write_text('{"nodes":[],"links":[]}')
    gp.unlink()
    gp.symlink_to(outside)
    with pytest.raises(cg.CodeGraphError):
        cg._read_graph_file(gp)


def test_verdict_facts_consistency():
    assert G("build_outcome",
             {"error": None, "code": None, "outcome": "success"},
             {"returncode_zero": False, "graph_is_file": False,
              "fallback_is_file": False}) is None
    assert G("build_outcome",
             {"error": None, "code": None, "outcome": "fail"},
             {"returncode_zero": False, "graph_is_file": False,
              "fallback_is_file": False})["outcome"] == "fail"
    assert G("status_finalize",
             {"error": None, "code": "not_built"},
             {"built": True, "is_file": True}) is None
    assert G("match_select",
             {"error": None, "code": None, "indices": [0]},
             {"rows": [{"index": 0, "error": None,
                        "label_match": False,
                        "id_match": False}]}) is None
    assert S({"action": "summary_slice", "chosen": [0, 1, 2]},
             {"phase": "summary_slice", "cap_index_text": "1",
              "ranked": [0, 1, 2]}) is None
    assert S({"action": "summary_slice", "chosen": [2]},
             {"phase": "summary_slice", "cap_index_text": "1",
              "ranked": [2, 0, 1]}) == {
                  "action": "summary_slice", "chosen": [2]}
    rows = [
        {"is_dict": True, "entry_index": 0, "tag_present": False,
         "missing_field": -1, "from_ok": True,
         "to_present": False, "start_le_moment": True,
         "moment_lt_end": None},
        {"is_dict": True, "entry_index": 1, "tag_present": False,
         "missing_field": -1, "from_ok": True,
         "to_present": False, "start_le_moment": False,
         "moment_lt_end": None}]
    assert S({"action": "graph", "active": [1], "expired": [0],
              "dropped_cross_space": 0},
             {"phase": "graph", "items_is_list": True,
              "rows": rows}) is None
    assert S({"action": "graph", "active": [0], "expired": [1],
              "dropped_cross_space": 0},
             {"phase": "graph", "items_is_list": True,
              "rows": rows}) is not None
    plan_rows = [
        {"is_dict": True, "entry_index": 0, "tag_present": False,
         "valid": True, "norm_id": 0, "expires_present": False},
        {"is_dict": True, "entry_index": 1, "tag_present": False,
         "valid": True, "norm_id": 1, "expires_present": False}]
    assert S({"action": "plan", "duplicate_groups": [[0, 1]],
              "expired": [0], "dropped_cross_space": 0},
             {"phase": "plan", "items_is_list": True,
              "rows": plan_rows}) is None
    assert S({"action": "refuse_from"},
             {"phase": "graph", "items_is_list": True,
              "rows": rows}) is None


def _fake(monkeypatch, verdicts):
    it = iter(verdicts)
    import src.dual_engine.graph_summary_judgement as gj
    monkeypatch.setattr(gj, "judge", lambda meth, env, p: next(it))


def test_summary_evil_and_text(monkeypatch):
    class EvilList(list):
        def __iter__(self):
            raise AssertionError("hook")

    class EvilDict(dict):
        def get(self, *a):
            raise AssertionError("hook")

    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "at_ok"},
                        {"action": "refuse_items_list"}])
    with pytest.raises(IntelError):
        gs.graph_path_check("alice", triples=EvilList([]),
                            at_time="2026-06-01T00:00:00Z")
    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "at_ok"},
                        {"action": "refuse_items_entry"}])
    with pytest.raises(IntelError):
        gs.graph_path_check("alice", triples=[EvilDict()],
                            at_time="2026-06-01T00:00:00Z")
    # secret/shadow triple field reads missing, never rides
    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "at_ok"},
                        {"action": "refuse_field", "field_index": 0}])
    with pytest.raises(IntelError):
        gs.graph_path_check(
            "alice",
            triples=[{"subject": SEC, "predicate": "p",
                      "object": "o",
                      "valid_from": "2026-01-01T00:00:00Z"}],
            at_time="2026-06-01T00:00:00Z")
    # shadow tag folds onto the canonical Space; foreign drops
    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "at_ok"},
                        {"action": "graph", "active": [0],
                         "expired": [], "dropped_cross_space": 1}])
    out = gs.graph_path_check(
        "ＡＬＩＣＥ",
        triples=[{"subject": "a", "predicate": "p", "object": "o",
                  "valid_from": "2026-01-01T00:00:00Z",
                  "space_id": "ALICE"},
                 {"subject": "b", "predicate": "p", "object": "o",
                  "valid_from": "2026-01-01T00:00:00Z",
                  "space_id": "mallory"}],
        at_time="2026-06-01T00:00:00Z")
    assert out["space_id"] == "ALICE"
    assert out["active"][0]["subject"] == "a"


def test_plan_shadow_dup_and_dup_id(monkeypatch):
    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "now_ok"},
                        {"action": "plan",
                         "duplicate_groups": [[0, 1]],
                         "expired": [], "dropped_cross_space": 0}])
    out = gs.memory_consolidation_plan("alice", entries=[
        {"id": "1", "text": "Hello World"},
        {"id": "2", "text": "Ｈｅｌｌｏ　Ｗｏｒｌｄ"}])
    assert out["duplicate_groups"] == [["1", "2"]]
    _fake(monkeypatch, [{"action": "space_ok"}, {"action": "now_ok"},
                        {"action": "refuse_entry"}])
    with pytest.raises(IntelError):
        gs.memory_consolidation_plan("alice", entries=[
            {"id": "1", "text": "same"},
            {"id": "1", "text": "same"}])


def test_explain_fold_and_secret_fields(tmp_path):
    gp = cg.graph_path("alice", tmp_path)
    gp.parent.mkdir(parents=True)
    gp.write_text(json.dumps({"nodes": [
        {"id": "a", "label": "Alpha", "api_key": SEC}],
        "links": []}))
    out = cg.explain(" alice ", "Ａｌｐｈａ", tmp_path)
    assert out["found"] is True
    assert out["space_id"] == "alice"
    assert "api_key" not in out["nodes"][0]
    with pytest.raises(cg.CodeGraphError):
        cg.explain("alice", SEC, tmp_path)
