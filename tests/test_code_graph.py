import importlib.util
import json
import shutil
import sys

import pytest

from src.ai import code_graph as cg

GRAPH = {
    "nodes": [
        {"id": "mod_alpha", "label": "alpha()", "source_file": "mod.py",
         "source_location": "L1"},
        {"id": "mod_beta", "label": "beta()", "source_file": "mod.py",
         "source_location": "L4"},
    ],
    "links": [
        {"source": "mod_alpha", "target": "mod_beta", "relation": "calls",
         "source_file": "mod.py", "source_location": "L2"},
    ],
}


def _seed(tmp_path, space="space-a"):
    gp = cg.graph_path(space, tmp_path)
    gp.parent.mkdir(parents=True)
    gp.write_text(json.dumps(GRAPH), encoding="utf-8")
    return gp


def test_status_and_explain(tmp_path):
    _seed(tmp_path)
    st = cg.status("space-a", tmp_path)
    assert st["built"] and st["nodes"] == 2 and st["links"] == 1
    ex = cg.explain("space-a", "alpha", tmp_path)
    assert ex["found"] and ex["links"][0]["relation"] == "calls"


def test_callers_and_space_isolation(tmp_path):
    _seed(tmp_path)
    ca = cg.callers("space-a", "beta", tmp_path)
    assert len(ca["links"]) == 1
    assert cg.space_dir("space-a", tmp_path) != cg.space_dir(
        "space-b", tmp_path)
    with pytest.raises(cg.CodeGraphError):
        cg.explain("space-b", "beta", tmp_path)
    assert cg.status("space-b", tmp_path)["built"] is False


def test_build_unavailable_honest(tmp_path, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: None)
    monkeypatch.setattr(importlib.util, "find_spec", lambda _: None)
    root = tmp_path / "repo"
    root.mkdir()
    with pytest.raises(cg.CodeGraphError, match="not installed"):
        cg.build("space-a", str(root), tmp_path / "base")
    assert cg.status("space-a", tmp_path / "base")["available"] is False


def test_build_rejects_bad_root(tmp_path):
    with pytest.raises(cg.CodeGraphError):
        cg.build("space-a", str(tmp_path / "nope"), tmp_path)


def test_graphify_cmd_falls_back_to_module_entry(monkeypatch):
    """payload 无 Scripts/graphify.exe 时回退 sys.executable -m graphify。"""
    monkeypatch.setattr(shutil, "which", lambda _: None)
    monkeypatch.setattr(importlib.util, "find_spec", lambda _: object())
    assert cg._graphify_cmd() == [sys.executable, "-m", "graphify"]
    monkeypatch.setattr(shutil, "which", lambda _: "/bin/graphify")
    assert cg._graphify_cmd() == ["/bin/graphify"]
