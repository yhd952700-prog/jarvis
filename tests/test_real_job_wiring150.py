"""Real-job wiring150: lru-cache-check entry via cachetools exit.

cachetools (MIT, locked 8.0.5) is declared in pyproject and locked,
but src/ had zero import of it and no daily entry Hughes could
reach (in-memory LRU authority named in disk_cache docstring).
Paste a comma-separated key sequence plus options.capacity, get
hits/misses/evicted/final LRU order from an isolated simulation;
no real cache is touched. Empty text, bad capacity or extra
options fail closed 400; missing library is honest 503 upstream.
"""
import random
from collections import OrderedDict

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import (
    TextToolRunRequest, get_catalog, run_tool)


def _reference(keys, capacity):
    cache = OrderedDict()
    hits = misses = 0
    evicted = []
    for key in keys:
        if key in cache:
            hits += 1
            cache.move_to_end(key)
        else:
            misses += 1
            cache[key] = True
            if len(cache) > capacity:
                old, _ = cache.popitem(last=False)
                evicted.append(old)
    return hits, misses, evicted, list(cache.keys())


def test_lru_cache_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "lru-cache-check" in tools
    tool = tools["lru-cache-check"]
    assert tool["library"] == "cachetools"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 113
    assert tool["frontend_entry"]["example_text"]


def test_lru_cache_check_runs_blind_and_fails_closed():
    pytest.importorskip("cachetools")

    ok = run_tool("lru-cache-check", TextToolRunRequest(
        text="a,b,a,c", options={"capacity": 2}))["result"]
    assert ok == {"capacity": 2, "sequence": ["a", "b", "a", "c"],
                  "hits": 1, "misses": 3, "evicted": ["b"],
                  "final_keys": ["a", "c"]}

    rng = random.Random(150)
    pool = ["sku-%d" % i for i in range(8)]
    for _ in range(50):
        capacity = rng.randint(1, 5)
        keys = [rng.choice(pool) for _ in range(rng.randint(1, 30))]
        got = run_tool("lru-cache-check", TextToolRunRequest(
            text=",".join(keys),
            options={"capacity": capacity}))["result"]
        hits, misses, evicted, final = _reference(keys, capacity)
        assert got["hits"] == hits
        assert got["misses"] == misses
        assert got["evicted"] == evicted
        assert got["final_keys"] == final

    for bad_text, bad_options in [
            ("", {"capacity": 2}), ("a,,b", {"capacity": 2}),
            ("a,b", {}), ("a,b", {"capacity": 0}),
            ("a,b", {"capacity": True}),
            ("a,b", {"capacity": "2"}),
            ("a,b", {"capacity": 2, "x": 1})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("lru-cache-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
