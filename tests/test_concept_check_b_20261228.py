"""concept-check-b 20261228: encoded concept/label/relation/
link spellings never matched, and empty/blank node ids
collapsed into one node (missing-id fix left blank ids)."""
import json

from src.ai import code_graph as cg


def _seed(tmp_path, nodes, links):
    gp = cg.graph_path("alice", tmp_path)
    gp.parent.mkdir(parents=True, exist_ok=True)
    gp.write_text(json.dumps({"nodes": nodes, "links": links}))


def test_encoded_concept_spellings_match(tmp_path):
    _seed(tmp_path, [
        {"id": "a", "label": "alpha()"},
        {"id": "c", "label": "café()"},
        {"id": "f", "label": "fish & chips"},
        {"id": "p", "label": "100% coverage"},
    ], [])
    for concept, node_id in [
            ("alph&#97;", "a"),
            ("alph%61", "a"),
            (r"\u0061lpha", "a"),
            ("caf&eacute;", "c"),
            ("fish & chips", "f"),
            ("100% coverage", "p")]:
        out = cg.explain("alice", concept, tmp_path)
        assert node_id in [n["id"] for n in out["nodes"]], concept


def test_encoded_label_and_relation_match(tmp_path):
    _seed(tmp_path, [
        {"id": "a", "label": "alph&#97;()"},
        {"id": "b", "label": "bnode"},
    ], [
        {"source": "a", "target": "b", "relation": r}
        for r in ["calls", "c&#97;lls", "c%61lls",
                  r"c\u0061lls", "call"]])
    out = cg.explain("alice", "alpha", tmp_path)
    assert [n["id"] for n in out["nodes"]] == ["a"]
    out = cg.callers("alice", "bnode", tmp_path)
    assert [l["relation"] for l in out["links"]] == [
        "calls", "c&#97;lls", "c%61lls", r"c\u0061lls"]


def test_encoded_link_id_matches_bare_node(tmp_path):
    _seed(tmp_path, [
        {"id": "alice", "label": "alicenode"},
        {"id": "x", "label": "xnode"},
    ], [
        {"source": s, "target": "x", "relation": "calls"}
        for s in ["&#97;lice", "%61lice", r"\u0061lice",
                  "alice", "Alice"]])
    out = cg.explain("alice", "alicenode", tmp_path)
    # Encoded spellings are the same id; case stays distinct
    # (graph-check-d), so "Alice" never rides in.
    assert [l["source"] for l in out["links"]] == [
        "&#97;lice", "%61lice", r"\u0061lice", "alice"]


def test_blank_id_nodes_stay_distinct(tmp_path):
    _seed(tmp_path, [
        {"id": "", "label": "emptyone"},
        {"id": "  ", "label": "emptytwo"},
        {"id": "\u00a0", "label": "nbspnode"},
        {"id": "x", "label": "xnode"},
    ], [{"source": "", "target": "x", "relation": "calls"},
        {"source": " ", "target": "x", "relation": "calls"}])
    for concept in ["emptyone", "emptytwo", "nbspnode"]:
        out = cg.explain("alice", concept, tmp_path)
        assert [n["label"] for n in out["nodes"]] == [concept]
        assert out["links"] == []
