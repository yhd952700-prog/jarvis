"""Audit-monetise wiring61: fast-fingerprint (xxhash) entry.

xxhash (BSD-2-Clause) single exit src.common.fast_hash was
library-layer only; Hughes cannot click it. Priority useful batch
from the 155 countdown (given 3 / restricted 19 / pending 133):
paste text, get XXH3-64/128 content fingerprints for dedupe/cache
keys/change detection (not a security hash). Empty text, bad seed
and extra options fail closed 400.
"""
import random
import string

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_fast_fingerprint_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "fast-fingerprint" in tools
    tool = tools["fast-fingerprint"]
    assert tool["library"] == "xxhash"
    assert tool["licence"] == "BSD-2-Clause"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 76
    assert tool["frontend_entry"]["example_text"]


def test_fast_fingerprint_runs_blind_and_fails_closed():
    pytest.importorskip("xxhash")
    from src.common.fast_hash import fast_hash64, fast_hash128

    ok = run_tool("fast-fingerprint", TextToolRunRequest(text="hello Jarvis"))
    assert ok["result"]["hash64"] == fast_hash64("hello Jarvis")
    assert ok["result"]["hash128"] == fast_hash128("hello Jarvis")
    assert len(ok["result"]["hash64"]) == 16
    assert len(ok["result"]["hash128"]) == 32
    assert ok["result"]["seed"] == 0
    assert ok["result"]["bytes"] == len("hello Jarvis".encode("utf-8"))

    seeded = run_tool("fast-fingerprint", TextToolRunRequest(
        text="hello Jarvis", options={"seed": 42}))
    assert seeded["result"]["hash64"] == fast_hash64("hello Jarvis", seed=42)
    assert seeded["result"]["hash64"] != ok["result"]["hash64"]

    rng = random.Random(61)
    alphabet = string.ascii_letters + string.digits + " \u4f60\u597d\u4e16\u754c"
    for _ in range(50):
        text = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 80)))
        seed = rng.randint(0, 2**32)
        got = run_tool("fast-fingerprint", TextToolRunRequest(
            text=text, options={"seed": seed}))
        assert got["result"]["hash64"] == fast_hash64(text, seed=seed)
        assert got["result"]["hash128"] == fast_hash128(text, seed=seed)
        assert got["result"]["bytes"] == len(text.encode("utf-8"))

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("hello", {"seed": -1}),
        ("hello", {"seed": True}),
        ("hello", {"seed": "42"}),
        ("hello", {"seed": 2**64}),
        ("hello", {"extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("fast-fingerprint", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
