"""ci-guard-value-cluster24: per-family text/enum/json/filename
raise faces delegate to the sole crm_value authorities, never
re-copy the raise bodies (24 faces)."""
import ast
import pathlib

import pytest

COMMON = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"
FACES = [
    ("airtable_value.py", "airtable_text_or_raise",
     "cleaned_text_or_raise"),
    ("asana_value.py", "asana_text_or_raise",
     "cleaned_text_or_raise"),
    ("box_value.py", "box_text_or_raise", "cleaned_text_or_raise"),
    ("box_value.py", "box_enum_or_raise", "exact_enum_or_raise"),
    ("confluence_value.py", "confluence_text_or_raise",
     "cleaned_text_or_raise"),
    ("confluence_value.py", "confluence_enum_or_raise",
     "enum_word_or_raise"),
    ("confluence_value.py", "_json_bounded",
     "json_bounded_or_raise"),
    ("confluence_value.py", "confluence_filename_or_raise",
     "filename_or_raise"),
    ("dropbox_value.py", "dbx_text_or_raise",
     "cleaned_text_or_raise"),
    ("dropbox_value.py", "dbx_enum_or_raise",
     "exact_enum_or_raise"),
    ("gitlab_value.py", "gitlab_text_or_raise",
     "cleaned_text_or_raise"),
    ("jira_value.py", "jira_text_or_raise",
     "cleaned_text_or_raise"),
    ("notion_value.py", "ntn_text_or_raise",
     "cleaned_text_or_raise"),
    ("pagerduty_value.py", "pagerduty_text_or_raise",
     "cleaned_text_or_raise"),
    ("slack_value.py", "slk_enum_or_raise", "exact_enum_or_raise"),
    ("trello_value.py", "trello_text_or_raise",
     "cleaned_text_or_raise"),
    ("wordpress_value.py", "wp_text_or_raise",
     "cleaned_text_or_raise"),
    ("wordpress_value.py", "wp_enum_or_raise",
     "enum_word_or_raise"),
    ("wordpress_value.py", "_json_bounded",
     "json_bounded_or_raise"),
    ("wordpress_value.py", "wp_filename_or_raise",
     "filename_or_raise"),
    ("zendesk_value.py", "zendesk_text_or_raise",
     "cleaned_text_or_raise"),
    ("zendesk_value.py", "zendesk_enum_or_raise",
     "enum_word_or_raise"),
    ("zendesk_value.py", "_json_bounded", "json_bounded_or_raise"),
    ("zendesk_value.py", "zendesk_filename_or_raise",
     "filename_or_raise"),
]


def test_no_copy_bodies_only_delegation():
    assert len(FACES) == 24
    for fname, func, authority in FACES:
        tree = ast.parse((COMMON / fname).read_text())
        nodes = [n for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name == func]
        assert len(nodes) == 1, (fname, func)
        body = [x for x in nodes[0].body
                if not (isinstance(x, ast.Expr)
                        and isinstance(x.value, ast.Constant))]
        assert [type(x).__name__ for x in body] == ["Return"], \
            (fname, func)
        ret = body[0].value
        assert isinstance(ret, ast.Call)
        assert isinstance(ret.func, ast.Name)
        assert ret.func.id == authority, (fname, func)


def test_behavior_preserved():
    from enum import Enum

    from src.common.confluence_value import (
        confluence_enum_or_raise, confluence_filename_or_raise,
        confluence_text_or_raise)
    from src.common.zendesk_value import zendesk_filename_or_raise

    assert confluence_text_or_raise(" hi ", "title") == "hi"
    with pytest.raises(ValueError, match="invalid confluence title"):
        confluence_text_or_raise("", "title")
    assert confluence_enum_or_raise(
        "OPEN", "status", ("open", "closed")) == "open"
    assert confluence_enum_or_raise(
        None, "status", ("open",), "open") == "open"
    with pytest.raises(ValueError, match="invalid confluence status"):
        confluence_enum_or_raise("banana", "status", ("open",))
    assert confluence_filename_or_raise("a.txt") == "a.txt"
    with pytest.raises(ValueError,
                       match="invalid confluence filename"):
        confluence_filename_or_raise("../a.txt")
    with pytest.raises(ValueError, match="invalid zendesk filename"):
        zendesk_filename_or_raise("a&b.txt")

    from src.common.box_value import box_enum_or_raise
    from src.common.crm_value import json_bounded_or_raise

    class Mode(Enum):
        OPEN = "open"

    assert box_enum_or_raise(Mode.OPEN, Mode, "mode") is Mode.OPEN
    with pytest.raises(ValueError, match="invalid box mode"):
        box_enum_or_raise("open", Mode, "mode")
    assert json_bounded_or_raise({"a": [1]}, "confluence",
                                 "fields") == {"a": [1]}
    with pytest.raises(ValueError, match="invalid confluence fields"):
        json_bounded_or_raise({"a": float("nan")}, "confluence",
                              "fields")
    with pytest.raises(ValueError, match="invalid confluence fields"):
        json_bounded_or_raise("x" * 100001, "confluence", "fields")
