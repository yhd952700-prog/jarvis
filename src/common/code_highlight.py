"""Code syntax-highlight tokenisation single exit, backed by
Pygments.

Pygments (BSD-2-Clause, the Pygments team) is the sole
authority for splitting source code into highlight tokens
(600+ languages); callers must not hand-roll lexers or import
pygments elsewhere. Markdown structure/rendering stays with
markdown-it-py (``src/common/markdown_structure.py``) and
terminal table width with rich -- different jobs, no dual
authority. This exit returns tokens only, never HTML, so no
escaping/sanitising decision is smuggled in here.
Fail-closed: non-str/oversized code, non-str/blank/unknown
language returns None, never raises and never guesses a
language. Daily entry (workbench) is still owed -- this exit
alone is not a user-facing completion.
"""
from __future__ import annotations

from pygments import lex
from pygments.lexers import get_all_lexers, get_lexer_by_name
from pygments.util import ClassNotFound

__all__ = ["supported_languages", "tokenize_code"]

_MAX_CODE_CHARS = 200_000
_MAX_LANGUAGE_CHARS = 64


def supported_languages() -> tuple[str, ...]:
    """Primary alias of every shipped lexer, sorted."""
    names = {
        aliases[0]
        for _name, aliases, _patterns, _mimes in get_all_lexers()
        if aliases
    }
    return tuple(sorted(names))


def tokenize_code(
    code: object, language: object = "python",
) -> tuple[tuple[str, str], ...] | None:
    """(token-type, text) pairs whose texts rejoin to ``code``.

    Token types are Pygments names verbatim (``Token.Keyword``
    etc.). Unknown/blank language or bad input reads None.
    """
    if type(code) is not str or len(code) > _MAX_CODE_CHARS:
        return None
    if type(language) is not str \
            or not 1 <= len(language) <= _MAX_LANGUAGE_CHARS:
        return None
    try:
        lexer = get_lexer_by_name(language, ensurenl=False, stripnl=False)
    except (ClassNotFound, TypeError, ValueError):
        return None
    try:
        return tuple(
            (str(kind), text) for kind, text in lex(code, lexer)
        )
    except Exception:
        return None
