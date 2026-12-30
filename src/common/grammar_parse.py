"""Grammar parsing via lark (MIT).

Single exit point: parsing text against a caller-supplied EBNF
grammar delegates to the mature ``lark`` library (MIT, Copyright
2017 Erez Shinan) instead of hand-written recursive-descent parsers
at call sites. Added 2026-12-30 patrol takeover86; verified by real
install/run (1.3.1 isolated target, LICENSE read, zero runtime
dependencies). Fail-closed pitfalls measured upstream and blocked
here: bad input raises UnexpectedToken/UnexpectedCharacters (a
crash, not a finding) and a grammar ``%import`` can pull rules from
files outside the supplied grammar -- so this exit only accepts
in-memory grammar/text strings within size caps, rejects any
``%import`` other than ``common.*``, and returns None on any
garbage, never a partial tree. The returned tree is plain data
{"rule", "children"} / {"token", "value"}; evaluating it is the
caller's job, this exit never executes grammar-defined code.
"""
from __future__ import annotations

import re

_MAX_GRAMMAR_CHARS = 20_000
_MAX_TEXT_CHARS = 100_000
_MAX_NODES = 50_000
_IMPORT_RE = re.compile(r"^\s*%import\s+(\S+)", re.MULTILINE)


def _grammar_allowed(grammar: str) -> bool:
    for target in _IMPORT_RE.findall(grammar):
        if not target.startswith("common."):
            return False
    return True


def _to_plain(node, counter: list) -> dict | None:
    counter[0] += 1
    if counter[0] > _MAX_NODES:
        return None
    children = getattr(node, "children", None)
    if children is None:
        return {"token": str(getattr(node, "type", "")), "value": str(node)}
    plain_children = []
    for child in children:
        plain = _to_plain(child, counter)
        if plain is None:
            return None
        plain_children.append(plain)
    return {"rule": str(node.data), "children": plain_children}


def parse_with_grammar(grammar: object, text: object):
    """Parse ``text`` with EBNF ``grammar``; plain tree or None.

    Garbage grammar/text, non-common %import, oversize input, or a
    parse failure all return None, never a partial tree.
    """
    if type(grammar) is not str or type(text) is not str:
        return None
    if not grammar.strip() or not text:
        return None
    if len(grammar) > _MAX_GRAMMAR_CHARS or len(text) > _MAX_TEXT_CHARS:
        return None
    if not _grammar_allowed(grammar):
        return None
    try:
        from lark import Lark
    except Exception:
        return None
    try:
        tree = Lark(grammar, parser="lalr").parse(text)
    except Exception:
        return None
    return _to_plain(tree, [0])
