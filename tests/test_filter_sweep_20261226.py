"""filter-sweep: filter judgement authority.

Defects: bool("false") is True (shell gate / use_shell); enum
filters reject ""/case/whitespace instead of normalizing to
no-filter/canonical; unescaped LIKE in tag-delete and employee
quality matching (%/_ in an id/name matches other rows);
OrmRepository.filter_by silently ignores an unknown column and
returns every row (fail-open filter).
"""
import sqlite3

import pytest


def test_bool_filter_authority():
    from src.common.filter_value import parse_bool_filter

    assert parse_bool_filter(True) is True
    assert parse_bool_filter(False) is False
    assert parse_bool_filter("false", True) is False
    assert parse_bool_filter(" FALSE ", True) is False
    assert parse_bool_filter("0", True) is False
    assert parse_bool_filter("no", True) is False
    assert parse_bool_filter("off", True) is False
    assert parse_bool_filter("true") is True
    assert parse_bool_filter("1") is True
    assert parse_bool_filter("yes") is True
    assert parse_bool_filter("on") is True
    assert parse_bool_filter(1) is True
    assert parse_bool_filter(0, True) is False
    # invalid / missing -> caller default (fail-closed at call sites)
    assert parse_bool_filter(None) is None
    assert parse_bool_filter("", False) is False
    assert parse_bool_filter("maybe", False) is False
    assert parse_bool_filter(2, False) is False
    assert parse_bool_filter([], False) is False


def test_enum_and_text_filter_authority():
    from src.common.filter_value import (
        enum_filter, normalize_filter_text, split_filter_list)

    assert normalize_filter_text(None) is None
    assert normalize_filter_text("  ") is None
    assert normalize_filter_text(" pending ") == "pending"
    assert normalize_filter_text(123) == "123"

    allowed = ("pending", "approved", "expired")
    assert enum_filter(None, allowed) is None
    assert enum_filter("", allowed) is None
    assert enum_filter("  ", allowed) is None
    assert enum_filter(" Pending ", allowed) == "pending"
    assert enum_filter("APPROVED", allowed) == "approved"
    with pytest.raises(ValueError):
        enum_filter("bogus", allowed)

    assert split_filter_list("a, b,,a, c ") == ["a", "b", "c"]
    assert split_filter_list("") == []
    assert split_filter_list(None) == []
    assert split_filter_list([" x ", "x", "", "y"]) == ["x", "y"]
    assert split_filter_list(",".join(str(i) for i in range(100)),
                             cap=5) == ["0", "1", "2", "3", "4"]


def test_exact_tag_like_pattern():
    from src.common.filter_value import exact_tag_like_pattern

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (tags TEXT)")
    rows = [
        ('["origin:%"]',),
        ('["origin:other"]',),
        ('["origin:a_b"]',),
        ('["origin:axb"]',),
        ('["origin:a%b"]',),
        ('["xorigin:a_b"]',),
    ]
    conn.executemany("INSERT INTO t VALUES (?)", rows)

    def hits(tag):
        return [r[0] for r in conn.execute(
            "SELECT tags FROM t WHERE tags LIKE ? ESCAPE '\\'",
            (exact_tag_like_pattern(tag),))]

    # % in the id must not wildcard-delete every derived copy
    assert hits("origin:%") == ['["origin:%"]']
    assert hits("origin:a_b") == ['["origin:a_b"]']
    assert hits("origin:a%b") == ['["origin:a%b"]']
    assert hits("origin:missing") == []


def test_shell_bool_string_not_truthy():
    from src.ai.world_interface import WorldRequest
    from src.ai.world_interface_shell_gate import _gate_authorize

    gate = _gate_authorize("human", lambda req: True)
    req = WorldRequest(adapter="shell", action="run",
                       params={"command": "ls", "shell": "false"})
    # shell="false" is not shell=True: no human arm token required
    assert gate(req) is True
    # shell-check: only a real True arms a shell (shell_flag sole
    # authority, downstream use_shell judged the same way), so a
    # string "true" never opens a real shell either.
    req2 = WorldRequest(adapter="shell", action="run",
                        params={"command": "ls", "shell": "true"})
    assert gate(req2) is True
    # A real shell=True without a human arm token is denied.
    req3 = WorldRequest(adapter="shell", action="run",
                        params={"command": "ls", "shell": True})
    assert gate(req3) is False


def test_repository_filter_fail_closed():
    from unittest.mock import MagicMock

    from src.integrations.orm_models import AIModel
    from src.integrations.storage import OrmRepository

    session = MagicMock()
    session.execute.return_value.scalars.return_value.all.return_value = []
    repo = OrmRepository(session, AIModel)
    with pytest.raises(ValueError):
        repo.filter_by(no_such_column="x")
    with pytest.raises(ValueError):
        repo.count(no_such_column="x")
    with pytest.raises(ValueError):
        repo.search("no_such_column", "x")
    # LIKE wildcards in the search pattern are literal
    repo.search("name", "50%_x")
    stmt = session.execute.call_args[0][0]
    params = stmt.compile().params
    assert any("50\\%\\_x" in str(v) for v in params.values()), params
