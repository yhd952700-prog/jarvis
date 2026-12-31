"""check a41: permission-flag garbage must not grant permission.

判定面第一参判得严，许可旗标（multiline/allow_newline/
allow_secret/allow_reserved/allow_empty/allow_zero/allow_none/
empty_ok/allow_str/body）却按真值判——multiline="false"、
allow_secret=1 这类垃圾真值直接放行换行/secret/空/零。
只有 exact True 才授予许可，垃圾读 False 形，良性原样。
"""
import ast
import pathlib

import pytest

from src.common.airtable_value import airtable_text_or_raise
from src.common.box_value import box_text_or_raise
from src.common.draft_value import clean_extra_metadata
from src.common.enterprise_value import ent_text
from src.common.github_value import text as github_text
from src.common.google_value import gw_text_or_raise
from src.common.intel_value import exact_text
from src.common.mail_value import mail_exact_text
from src.common.mcp_value import mcp_unsafe_text
from src.common.payload_value import valid_bound
from src.common.payment_value import require_minor_amount
from src.common.policy_value import clean_text_or_none
from src.common.relay_value import port_or_none
from src.common.ticket_value import ticket_text_or_none
from src.common.timestamp_value import judged_epoch
from src.common.warning_value import label_or_none

GARBAGE = ["false", "true", 1, 0, [], [1], {}, None, 1.5, b"x"]


def test_garbage_permission_flag_grants_nothing():
    for g in GARBAGE:
        with pytest.raises(ValueError):
            airtable_text_or_raise("a\nb", "x", 255, multiline=g)
        with pytest.raises(ValueError):
            ent_text("a\nb", "x", 255, multiline=g)
        assert clean_text_or_none("a\nb", 255, multiline=g) is None
        assert github_text("a\nb", 255, allow_newline=g) == ""
        assert exact_text("a\nb", 255, allow_newline=g) is None
        assert mail_exact_text("a\nb", 255, multiline=g) == ""
        assert mcp_unsafe_text("a\nb", multiline=g) is True
        assert ticket_text_or_none("a\nb", 255, multiline=g) is None
        with pytest.raises(ValueError):
            box_text_or_raise("password: hunter2example", "x", 255,
                              allow_secret=g)
        assert clean_extra_metadata({"approved_by": "x"},
                                    allow_reserved=g) == {}
        with pytest.raises(ValueError):
            gw_text_or_raise(None, "x", allow_empty=g)
        assert label_or_none("", allow_empty=g) is None
        with pytest.raises(ValueError):
            require_minor_amount(0, allow_zero=g)
        assert port_or_none(0, allow_zero=g) is None
        assert valid_bound(None, allow_none=g) is False
        assert judged_epoch("123", allow_str=g) is None


def test_exact_true_still_grants_and_census_floor():
    assert airtable_text_or_raise("a\nb", "x", 255, multiline=True) \
        == "a\nb"
    assert clean_text_or_none("a\nb", 255, multiline=True) == "a\nb"
    assert github_text("a\nb", 255, allow_newline=True) == "a\nb"
    assert box_text_or_raise("password: hunter2example", "x", 255,
                             allow_secret=True) \
        == "password: hunter2example"
    assert clean_extra_metadata({"approved_by": "x"},
                                allow_reserved=True) \
        == {"approved_by": "x"}
    assert gw_text_or_raise(None, "x", allow_empty=True) == ""
    assert label_or_none("", allow_empty=True) == ""
    assert require_minor_amount(0, allow_zero=True) == 0
    assert port_or_none(0, allow_zero=True) == 0
    assert valid_bound(None, allow_none=True) is True
    assert judged_epoch("123", allow_str=True) == 123.0
    assert airtable_text_or_raise("ab", "x", 255) == "ab"
    # 普查下限：许可旗标 exact-True 判定站点不得删缩回真值形
    root = pathlib.Path(__file__).resolve().parents[1] \
        / "src" / "common"
    flags = {"multiline", "allow_newline", "allow_secret",
             "allow_reserved", "allow_empty", "allow_zero",
             "allow_none", "empty_ok", "allow_str", "body"}
    sites = 0
    for path in root.glob("*_value.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare) \
                    and isinstance(node.left, ast.Name) \
                    and node.left.id in flags \
                    and len(node.ops) == 1 \
                    and isinstance(node.ops[0], (ast.Is, ast.IsNot)) \
                    and isinstance(node.comparators[0], ast.Constant) \
                    and node.comparators[0].value is True:
                sites += 1
    assert sites >= 100
