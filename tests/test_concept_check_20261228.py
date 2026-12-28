"""concept-check 20261228: concept shadow spellings never
matched (separator/diacritic/homoglyph/paren forms), typed
node ids conflated in link matching (True/1/1.0),
missing-id nodes collapsed into one, and non-string
label/id matched through their repr."""
import json

import pytest

from src.ai import code_graph as cg


def _seed(tmp_path, nodes, links):
    gp = cg.graph_path("alice", tmp_path)
    gp.parent.mkdir(parents=True, exist_ok=True)
    gp.write_text(json.dumps({"nodes": nodes, "links": links}))


def test_concept_shadow_spellings_match(tmp_path):
    _seed(tmp_path, [
        {"id": "mod_alpha_beta", "label": "alphaBeta()"},
        {"id": "n1", "label": "café()"},
        {"id": "n2", "label": "snake_case()"},
        {"id": "n3", "label": "myFunc()"},
    ], [])
    for concept, node_id in [
            ("alpha beta", "mod_alpha_beta"),
            ("mod-alpha", "mod_alpha_beta"),
            ("(alpha)", "mod_alpha_beta"),
            ("cafe", "n1"),
            ("snake case", "n2"),
            ("my func", "n3"),
            ("my_func", "n3"),
            ("аlpha", "mod_alpha_beta")]:  # Cyrillic а
        out = cg.explain("alice", concept, tmp_path)
        assert node_id in [n["id"] for n in out["nodes"]], concept


def test_separator_only_concept_required(tmp_path):
    _seed(tmp_path, [{"id": "a", "label": "alpha"}], [])
    for concept in ["---", "( )", "___"]:
        with pytest.raises(cg.CodeGraphError, match="concept required"):
            cg.explain("alice", concept, tmp_path)
    # Concept gate precedes the load gate: an invalid concept
    # on an unbuilt space is concept_required, not not_built.
    with pytest.raises(cg.CodeGraphError, match="concept required"):
        cg.explain("bob", "---", tmp_path)


def test_typed_ids_never_conflate_links(tmp_path):
    _seed(tmp_path, [
        {"id": True, "label": "boolnode"},
        {"id": 1, "label": "intnode"},
        {"id": 1.0, "label": "floatnode"},
        {"id": -0.0, "label": "negzero"},
        {"id": 0.0, "label": "floatzero"},
        {"id": "x", "label": "xnode"},
    ], [
        {"source": 1, "target": "x", "relation": "calls"},
        {"source": "x", "target": True, "relation": "calls"},
        {"source": 0.0, "target": "x", "relation": "calls"},
    ])
    out = cg.explain("alice", "boolnode", tmp_path)
    assert [(l["source"], l["target"]) for l in out["links"]] == [
        ("x", True)]
    out = cg.explain("alice", "intnode", tmp_path)
    assert [(l["source"], l["target"]) for l in out["links"]] == [
        (1, "x")]
    # -0.0 normalizes to 0.0 in document cleaning (the
    # memory authority contract), so the two rows are one
    # cleaned id and dedupe keeps one, consistently linked.
    out = cg.explain("alice", "floatzero", tmp_path)
    assert [n["label"] for n in out["nodes"]] == ["floatzero"]
    assert [(l["source"], l["target"]) for l in out["links"]] == [
        (0.0, "x")]
    out = cg.callers("alice", "boolnode", tmp_path)
    assert [(l["source"], l["target"]) for l in out["links"]] == [
        ("x", True)]


def test_missing_id_nodes_stay_distinct(tmp_path):
    _seed(tmp_path, [
        {"label": "noidone"},
        {"label": "noidtwo"},
        {"id": "x", "label": "xnode"},
    ], [{"source": None, "target": "x", "relation": "calls"}])
    out = cg.explain("alice", "noidone", tmp_path)
    assert [n["label"] for n in out["nodes"]] == ["noidone"]
    assert out["links"] == []
    out = cg.explain("alice", "noidtwo", tmp_path)
    assert [n["label"] for n in out["nodes"]] == ["noidtwo"]
    assert out["links"] == []


def test_non_string_label_id_never_repr_match(tmp_path):
    _seed(tmp_path, [
        {"id": "num", "label": 12345},
        {"id": "obj", "label": {"inner": "hiddenword"}},
        {"id": "lst", "label": ["listword"]},
        {"id": 6789, "label": "numericid"},
    ], [])
    for concept in ["12345", "hiddenword", "listword", "inner",
                    "6789"]:
        out = cg.explain("alice", concept, tmp_path)
        assert out["found"] is False, concept
    out = cg.explain("alice", "numericid", tmp_path)
    assert out["found"] is True


def test_callers_relation_shadow_spellings(tmp_path):
    _seed(tmp_path,
          [{"id": "a", "label": "anode"},
           {"id": "b", "label": "bnode"}],
          [{"source": "a", "target": "b", "relation": r}
           for r in ["calls", "cаlls", "calls.", "call",
                     "called_by"]])  # Cyrillic а in second
    out = cg.callers("alice", "bnode", tmp_path)
    assert [l["relation"] for l in out["links"]] == [
        "calls", "cаlls", "calls."]
