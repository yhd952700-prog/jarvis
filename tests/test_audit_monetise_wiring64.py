"""Audit-monetise wiring64: sorted-list (sortedcontainers) entry.

sortedcontainers (Apache-2.0) single exit src.common.sorted_container
was library-layer only; Hughes cannot click it. Priority useful batch
from the 155 countdown (given 3 / restricted 19 / pending 133): paste
one item per line, get them sorted -- supplier names, price lists.
Empty input, bad mode, non-numeric lines in numeric mode and extra
options fail closed 400; a missing library is an honest 503 upstream,
never a fake result.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_sorted_list_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "sorted-list" in tools
    tool = tools["sorted-list"]
    assert tool["library"] == "sortedcontainers"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 79
    assert tool["frontend_entry"]["example_text"]


def test_sorted_list_runs_blind_and_fails_closed():
    pytest.importorskip("sortedcontainers")
    from src.common.sorted_container import sorted_list

    ok = run_tool("sorted-list", TextToolRunRequest(
        text="banana\napple\ncherry"))
    assert ok["result"]["sorted"] == ["apple", "banana", "cherry"]
    assert ok["result"]["count"] == 3

    numeric = run_tool("sorted-list", TextToolRunRequest(
        text="7.19\n2.5\n10", options={"mode": "numeric"}))
    assert numeric["result"]["sorted"] == [2.5, 7.19, 10]

    rng = random.Random(64)
    for _ in range(50):
        items = [f"item{rng.randint(0, 999):03d}" for _ in range(12)]
        got = run_tool("sorted-list", TextToolRunRequest(
            text="\n".join(items)))
        assert got["result"]["sorted"] == sorted_list(items)
        assert got["result"]["count"] == len(items)

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   \n  \n", {}),
        ("a\nb", {"mode": "sideways"}),
        ("a\nb", {"mode": 1}),
        ("1\nx", {"mode": "numeric"}),
        ("1\nnan", {"mode": "numeric"}),
        ("1\ninf", {"mode": "numeric"}),
        ("a\nb", {"extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("sorted-list", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
