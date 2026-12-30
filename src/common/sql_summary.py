"""SQL text summary single exit, backed by sqlparse.

sqlparse (BSD-3-Clause, Copyright (c) 2016, Andi Albrecht) is the
sole authority for splitting/classifying SQL text in Jarvis; callers
must not hand-roll semicolon splitting (string literals may contain
semicolons) or import sqlparse elsewhere. Executing SQL stays with
sqlite3 (sqlite_store) -- different job, no dual authority. Only a
summary is exposed (statement count, statement types, token/comment/
string-literal counts); literal and identifier values are never
exported. Statement type UNKNOWN is kept honest (sqlparse is
non-validating; e.g. PRAGMA/BEGIN classify UNKNOWN), never guessed.
Fail-closed: non-str, empty/whitespace/comment-only, punctuation-only
or oversized (>1 MiB) input returns None, never raises. Daily entry
(workbench) is still owed -- this exit alone is not a user-facing
completion.
"""
from __future__ import annotations

import sqlparse
from sqlparse import tokens as T

__all__ = ["sql_summary"]

_MAX_SQL_CHARS = 1024 * 1024


def sql_summary(text: object) -> dict | None:
    if not isinstance(text, str):
        return None
    if not text.strip() or len(text) > _MAX_SQL_CHARS:
        return None
    try:
        statements = sqlparse.parse(text)
    except Exception:
        return None
    types: list[str] = []
    token_count = 0
    comment_count = 0
    string_literal_count = 0
    for statement in statements:
        meaningful = 0
        for token in statement.flatten():
            if token.ttype in T.Whitespace or token.ttype in T.Newline:
                continue
            if token.ttype in T.Comment:
                comment_count += 1
                continue
            if token.ttype in T.Punctuation:
                continue
            meaningful += 1
            token_count += 1
            if token.ttype in T.String:
                string_literal_count += 1
        if meaningful:
            types.append(statement.get_type() or "UNKNOWN")
    if not types:
        return None
    return {
        "statement_count": len(types),
        "types": tuple(types),
        "token_count": token_count,
        "comment_count": comment_count,
        "string_literal_count": string_literal_count,
    }
