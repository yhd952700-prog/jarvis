"""Audit-monetise wiring22: graph-path entry.

NetworkX (BSD-3-Clause) single exit src.common.graph_algo was
library-layer only with no text-tools entry; Hughes cannot click
it. Priority useful batch from the 155 countdown (given 3 /
restricted 19 / pending 133): paste edge lines, get weighted
shortest path plus connected components.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

EDGES = "A B 1\nB D 1\nA C 5\nC D 5\nX Y 1\n"


def test_graph_path_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "graph-path" in tools
    tool = tools["graph-path"]
    assert tool["library"] == "networkx"
    assert tool["licence"] == "BSD-3-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 45
    assert tool["frontend_entry"]["example_text"]


def test_graph_path_runs_blind_and_fails_closed():
    pytest.importorskip("networkx")
    from src.common.graph_algo import shortest_path

    ok = run_tool("graph-path", TextToolRunRequest(
        text=EDGES, options={"source": "A", "target": "D"}))
    assert ok["result"]["path"] == ["A", "B", "D"]
    assert ok["result"]["hops"] == 2
    assert ok["result"]["components"] == [["A", "B", "C", "D"], ["X", "Y"]]

    rng = random.Random(22)
    for _ in range(50):
        nodes = [chr(65 + i) for i in range(8)]
        pairs = [(a, b) for i, a in enumerate(nodes) for b in nodes[i + 1:]]
        rng.shuffle(pairs)
        edges = [(a, b, rng.randint(1, 9)) for a, b in pairs[:12]]
        text = "\n".join(f"{a} {b} {w}" for a, b, w in edges)
        expect = shortest_path(edges, "A", "H")
        if expect is None:
            continue
        got = run_tool("graph-path", TextToolRunRequest(
            text=text, options={"source": "A", "target": "H"}))
        assert got["result"]["path"] == expect

    from fastapi import HTTPException
    bad = [("", {"source": "A", "target": "D"}),
           ("A B nope", {"source": "A", "target": "B"}),
           ("A B -1", {"source": "A", "target": "B"}),
           ("A B", {"source": "A", "target": "Z"}),
           ("A B\nC D", {"source": "A", "target": "D"}),
           ("A B", {})]
    for text, options in bad:
        with pytest.raises(HTTPException) as exc:
            run_tool("graph-path",
                     TextToolRunRequest(text=text, options=options))
        assert exc.value.status_code == 400
