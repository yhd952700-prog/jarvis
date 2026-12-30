"""CSS parsing single exit, backed by tinycss2.

tinycss2 (BSD-3-Clause, Simon Sapin and contributors) is the
sole authority for CSS stylesheet / declaration parsing; callers
must not hand-roll brace splitting or import tinycss2 elsewhere.
HTML parsing stays with lxml (``html_text``), HTML sanitising
with nh3 (``html_sanitize``), and selector matching is not this
module's job -- different jobs, no dual authority. Fail-closed:
non-text input, oversized input, and any tinycss2 ParseError
return None, never raise and never guess. CSS-spec error
recovery (e.g. an unclosed block at EOF) follows tinycss2.
Daily entry (workbench) is still owed -- this exit alone is
not a user-facing completion.
"""
from __future__ import annotations

import tinycss2
from tinycss2 import ast

__all__ = ["parse_declarations", "parse_stylesheet"]

_MAX_TEXT = 2_000_000
_MAX_RULES = 50_000
_MAX_DEPTH = 4


def _valid_text(text: object) -> bool:
    return isinstance(text, str) and len(text) <= _MAX_TEXT


def _declarations(nodes: object) -> list[dict] | None:
    out: list[dict] = []
    for node in nodes:  # type: ignore[union-attr]
        if isinstance(node, ast.ParseError):
            return None
        if not isinstance(node, ast.Declaration):
            return None
        out.append({
            "name": node.name,
            "value": tinycss2.serialize(node.value).strip(),
            "important": bool(node.important),
        })
    return out


def parse_declarations(text: object) -> list[dict] | None:
    """Parse a declaration list (``color: red; width: 44px``).

    Returns [{name, value, important}], [] for empty text, or
    None for garbage / non-text / oversized input.
    """
    if not _valid_text(text):
        return None
    try:
        nodes = tinycss2.parse_declaration_list(
            text, skip_comments=True, skip_whitespace=True,
        )
    except Exception:
        return None
    return _declarations(nodes)


def _rule(node: object, depth: int) -> dict | None:
    if isinstance(node, ast.ParseError) or depth > _MAX_DEPTH:
        return None
    if isinstance(node, ast.QualifiedRule):
        decls = _declarations(tinycss2.parse_declaration_list(
            node.content, skip_comments=True, skip_whitespace=True,
        ))
        if decls is None:
            return None
        return {
            "kind": "qualified",
            "selector": tinycss2.serialize(node.prelude).strip(),
            "declarations": decls,
        }
    if isinstance(node, ast.AtRule):
        result: dict = {
            "kind": "at",
            "at_keyword": node.at_keyword,
            "prelude": tinycss2.serialize(node.prelude).strip(),
        }
        if node.content is None:
            result["declarations"] = []
            return result
        nested = tinycss2.parse_rule_list(
            node.content, skip_comments=True, skip_whitespace=True,
        )
        if nested and all(
            isinstance(n, (ast.QualifiedRule, ast.AtRule))
            for n in nested
        ):
            rules = [_rule(n, depth + 1) for n in nested]
            if any(r is None for r in rules):
                return None
            result["rules"] = rules
            return result
        decls = _declarations(tinycss2.parse_declaration_list(
            node.content, skip_comments=True, skip_whitespace=True,
        ))
        if decls is None:
            return None
        result["declarations"] = decls
        return result
    return None


def parse_stylesheet(text: object) -> list[dict] | None:
    """Parse a stylesheet into qualified / at rules.

    Qualified rules carry selector + declarations; at-rules
    carry at_keyword + prelude plus nested ``rules`` (@media,
    @keyframes) or ``declarations`` (@font-face, @import).
    None for garbage / non-text / oversized input.
    """
    if not _valid_text(text):
        return None
    try:
        nodes = tinycss2.parse_stylesheet(
            text, skip_comments=True, skip_whitespace=True,
        )
    except Exception:
        return None
    if len(nodes) > _MAX_RULES:
        return None
    rules = [_rule(node, 0) for node in nodes]
    if any(rule is None for rule in rules):
        return None
    return rules  # type: ignore[return-value]
