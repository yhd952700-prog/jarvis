"""Code graph judgement: TS sole authority (dual158 A)."""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from src.ai import code_graph as cg
from src.dual_engine import code_graph_judgement as contract

GRAPH = {
    "nodes": [
        {"id": "mod_alpha", "label": "alpha()"},
        {"id": "mod_beta", "label": "beta()"},
        {"id": "mod_alpha", "label": "alpha2()"},
        {"id": "mod_gamma", "label": "gamma()"},
    ],
    "links": [
        {"source": "mod_alpha", "target": "mod_beta",
         "relation": "calls"},
        {"source": "mod_gamma", "target": "mod_alpha",
         "relation": "imports"},
        {"source": "mod_beta", "target": "mod_gamma",
         "relation": "calls"},
    ],
}


def _seed(tmp_path, space="space-a", graph=GRAPH):
    gp = cg.graph_path(space, tmp_path)
    gp.parent.mkdir(parents=True)
    gp.write_text(json.dumps(graph), encoding="utf-8")
    return gp


def test_contract_methods_and_envelope():
    assert frozenset({
        "space_gate", "load_gate", "concept_gate",
        "nodes_dedupe", "match_select", "link_select",
        "callers_filter", "status_finalize",
        "build_preflight", "build_outcome",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp-a ") == "sp-a"


def test_status_explain_callers_through_core(tmp_path):
    _seed(tmp_path)
    st = cg.status("space-a", tmp_path)
    assert st["built"] is True
    assert st["nodes"] == 4
    assert st["links"] == 3
    ex = cg.explain("space-a", " ALPHA() ", tmp_path)
    # duplicate id collapses to the last node, first position
    assert [n["label"] for n in ex["nodes"]] == ["alpha2()"]
    assert ex["found"] is True
    assert len(ex["links"]) == 2
    ca = cg.callers("space-a", "beta", tmp_path)
    assert [link["source"] for link in ca["links"]] == ["mod_alpha"]
    miss = cg.explain("space-a", "zzz", tmp_path)
    assert miss["found"] is False
    assert miss["links"] == []


def test_gates_through_core(tmp_path, monkeypatch):
    with pytest.raises(cg.CodeGraphError, match="space_id required"):
        cg.space_dir("  ", tmp_path)
    with pytest.raises(cg.CodeGraphError, match="not built"):
        cg.explain("space-b", "beta", tmp_path)
    _seed(tmp_path)
    with pytest.raises(cg.CodeGraphError, match="concept required"):
        cg.explain("space-a", " () ", tmp_path)
    assert cg.status("space-b", tmp_path)["built"] is False
    monkeypatch.setattr(shutil, "which", lambda _: None)
    monkeypatch.setattr(cg.importlib.util, "find_spec", lambda _: None)
    root = tmp_path / "repo"
    root.mkdir()
    with pytest.raises(cg.CodeGraphError, match="not a directory"):
        cg.build("space-a", str(tmp_path / "nope"), tmp_path)
    with pytest.raises(cg.CodeGraphError, match="not installed"):
        cg.build("space-a", str(root), tmp_path)


def test_build_outcomes_through_core(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    monkeypatch.setattr(shutil, "which", lambda _: "/bin/graphify")

    def fake_run(cmd, **kwargs):
        gp = cg.graph_path("space-a", tmp_path / "base")
        gp.parent.mkdir(parents=True, exist_ok=True)
        gp.write_text(json.dumps(GRAPH), encoding="utf-8")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    got = cg.build("space-a", str(root), tmp_path / "base")
    assert got["built"] is True
    assert got["nodes"] == 4

    def failing_run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 1, "", "boom")

    monkeypatch.setattr(subprocess, "run", failing_run)
    with pytest.raises(cg.CodeGraphError, match="build failed: boom"):
        cg.build("space-b", str(root), tmp_path / "base2")


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    _seed(tmp_path)

    def boom(*args, **kwargs):
        raise contract.CodeGraphContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    with pytest.raises(contract.CodeGraphContractError):
        cg.explain("space-a", "alpha", tmp_path)
    with pytest.raises(contract.CodeGraphContractError):
        cg.status("space-a", tmp_path)
