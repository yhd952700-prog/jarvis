"""JSON Lines codec via jsonlines (BSD-3-Clause).

Single exit point: JSONL parse/dump delegates to the mature
``jsonlines`` library (BSD-3-Clause, Copyright (c) 2016 wouter
bolsterlee) instead of hand-written splitlines+json.loads loops at
call sites. Added 2026-12-30 patrol takeover79; verified by real
install/run (4.0.0 isolated target, LICENSE.rst read). Transitive
attrs already in uv.lock.
Fail-closed pitfalls measured upstream and blocked here: a top-level
null line raises InvalidLineError on read (so dump refuses None
items, which would be unreadable), blank lines raise, invalid JSON
raises, non-serializable values raise TypeError, and non-finite
floats would emit invalid NaN/Infinity tokens. Anything garbage
-> None, never a partial list.
"""
from __future__ import annotations

import io
import math

_MAX_CHARS = 10_000_000
_MAX_ITEMS = 100_000
# Same depth bound as json_codec._MAX_DEPTH: a 3000-deep row
# passed the visit budget and the writer happily emitted it
# in CI, while every other JSON face refuses past 64
# (orphan cluster48).
_MAX_DEPTH = 64


def _lib():
    try:
        import jsonlines
    except Exception:
        return None
    return jsonlines


def _finite(value: object) -> bool:
    # Iterative with an expanded-visit budget: the recursive
    # form crashed RecursionError on deep/cyclic rows instead
    # of reading garbage, and a doubling DAG expanded
    # exponentially before the writer ever ran
    # (ci-check-cluster-a25).
    stack = [(value, 0)]
    visits = 0
    while stack:
        item, depth = stack.pop()
        visits += 1
        if visits > 1_000_000 or depth > _MAX_DEPTH:
            return False
        if type(item) is float:
            if not math.isfinite(item):
                return False
        elif type(item) is dict:
            for key, sub in item.items():
                if type(key) is not str:
                    return False
                stack.append((sub, depth + 1))
        elif type(item) in (list, tuple):
            stack.extend((sub, depth + 1) for sub in item)
        elif type(item) not in (str, int, bool, type(None)):
            return False
    return True


def parse_jsonl(text: object):
    """List of JSON values from JSONL text; None on garbage."""
    if type(text) is not str or len(text) > _MAX_CHARS:
        return None
    if text == "":
        return []
    lib = _lib()
    if lib is None:
        return None
    try:
        rows = list(lib.Reader(io.StringIO(text)))
    except Exception:
        return None
    if len(rows) > _MAX_ITEMS:
        return None
    return rows


def dump_jsonl(rows: object):
    """JSONL text from a list/tuple of JSON values; None on garbage."""
    if type(rows) not in (list, tuple) or len(rows) > _MAX_ITEMS:
        return None
    for row in rows:
        if row is None or not _finite(row):
            return None
    lib = _lib()
    if lib is None:
        return None
    buf = io.StringIO()
    try:
        with lib.Writer(buf) as writer:
            writer.write_all(rows)
    except Exception:
        return None
    out = buf.getvalue()
    return out if len(out) <= _MAX_CHARS else None
