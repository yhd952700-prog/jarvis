"""Real-job wiring147: cosine-similarity entry via numpy single exit.

numpy (BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0) cosine
single exit src/common/cosine.py had no daily entry. Paste two vectors
(one per line, comma/space separated), get similarity in [-1, 1] plus
dimension; malformed/dimension-mismatch/zero-vector/extra-options
fails closed 400; missing library is honest 503 upstream.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_cosine_similarity_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "cosine-similarity" in tools
    tool = tools["cosine-similarity"]
    assert tool["library"] == "numpy"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 93
    assert tool["frontend_entry"]["example_text"]


def test_cosine_similarity_runs_blind_and_fails_closed():
    pytest.importorskip("numpy")
    from src.common.cosine import cosine_similarity

    ok = run_tool("cosine-similarity", TextToolRunRequest(
        text="1, 0\n1, 1", options={}))
    assert ok["result"]["dimensions"] == 2
    assert ok["result"]["similarity"] == pytest.approx(0.7071067811865475)

    rng = random.Random(147)
    for _ in range(50):
        dim = rng.randint(1, 12)
        left = [rng.uniform(-5, 5) for _ in range(dim)]
        right = [rng.uniform(-5, 5) for _ in range(dim)]
        text = (", ".join(repr(v) for v in left) + "\n"
                + " ".join(repr(v) for v in right))
        got = run_tool("cosine-similarity", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got["dimensions"] == dim
        assert got["similarity"] == pytest.approx(
            cosine_similarity(left, right))

    for bad_text, bad_options in [
            ("", {}), ("1,2", {}), ("1,2\n3", {}), ("0,0\n1,1", {}),
            ("1,2\n0,0", {}), ("a,b\n1,2", {}), ("nan,1\n1,2", {}),
            ("inf,1\n1,2", {}), ("1,2\n3,4\n5,6", {}),
            ("1,2\n3,4", {"x": 1})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("cosine-similarity", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
