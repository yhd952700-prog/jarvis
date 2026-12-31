"""check a40: sibling key/name/choices/location/prefix/default garbage.

判定面第一参判得严，第二参 key/name 拿来就 .get——不可哈希垃圾
（list/dict）崩 unhashable，choices/location/prefix/default 同病。
垃圾兄弟参读各面既有垃圾形，良性原样。
"""
from src.common.approval_value import row_field
from src.common.browser_value import exact_choice_or_none
from src.common.clickup_value import clickup_rows
from src.common.compat_value import canonical_rename_name
from src.common.confluence_value import confluence_rows
from src.common.crm_value import (
    crm_dict_rows, crm_page, crm_total_value, nested_dict_value)
from src.common.csv_value import csv_row_dict
from src.common.download_value import artifact_filename
from src.common.failure_value import failure_record_text
from src.common.gateway_value import info_count, prefixes_or_default
from src.common.group_value import clean_group_chat_row
from src.common.hotkey_value import env_flag
from src.common.installer_value import env_text as installer_env_text
from src.common.jira_value import jira_rows
from src.common.mail_value import mail_rows
from src.common.observe_value import env_text as observe_env_text
from src.common.pagerduty_value import pagerduty_rows
from src.common.salesforce_value import sf_dict_list
from src.common.slack_value import slk_page
from src.common.wordpress_value import wp_total_value
from src.common.zendesk_value import zendesk_rows

GARBAGE = [None, 123, 1.5, True, b"x", ["x"], {"x": 1}, object()]
DATA = {"results": [{"a": 1}], "total": 3, "x": [{"a": 1}]}


def test_garbage_sibling_key_reads_garbage_form():
    for g in GARBAGE:
        assert row_field(DATA, g) is None
        assert confluence_rows(DATA, g) == []
        assert nested_dict_value(DATA, g) == {}
        assert crm_page(DATA, g) == ([], None, False)
        assert crm_total_value(DATA, g) == 0
        assert crm_dict_rows(DATA, g) == []
        assert info_count(DATA, g) == 0
        assert env_flag({"x": "true"}, g) is False
        assert installer_env_text({"x": "v"}, g) is None
        assert mail_rows(DATA, g) == []
        assert observe_env_text({"x": "v"}, g) == ""
        assert pagerduty_rows(DATA, g) == []
        assert sf_dict_list(DATA, g) == []
        assert slk_page(DATA, g) == ([], None)
        assert wp_total_value(DATA, g) == 0
        assert zendesk_rows(DATA, g) == []
        assert clickup_rows(DATA, g) == []
        assert failure_record_text(DATA, g) == ""
        if g is not None:  # jira key=None 是合法形（data 本身即行表）
            assert jira_rows(DATA, g) == []
    assert observe_env_text(None, "x") == ""
    assert observe_env_text(["x"], "x") == ""


def test_garbage_other_sibling_params_and_benign_unchanged():
    for g in GARBAGE:
        if type(g) is not list:  # list choices 是合法形
            assert exact_choice_or_none("x", g) is None
        assert canonical_rename_name("jarvis.foo", g, "liuhao.") is None
        assert canonical_rename_name("jarvis.foo", "jarvis.", g) is None
        assert csv_row_dict(g, ["1"]) == {} or g == ["x"]
        assert csv_row_dict(["a"], g) == ({"a": "x"} if g == ["x"] else {"a": ""})
        assert artifact_filename("1.0", g).endswith(".zip")
        assert prefixes_or_default(None, g) == (("x",) if g == ["x"] else ())
        row = clean_group_chat_row(g, [])
        assert row["id"] == "" and row["member_bot_ids"] == []
    assert canonical_rename_name("jarvis.foo", "", "liuhao.") is None
    # 良性原样
    assert row_field(DATA, "total") == 3
    assert confluence_rows(DATA) == [{"a": 1}]
    assert crm_total_value(DATA) == 3
    assert jira_rows([{"a": 1}]) == [{"a": 1}]
    assert exact_choice_or_none("x", ("x", "y")) == "x"
    assert canonical_rename_name("Jarvis.foo", "jarvis.", "liuhao.") \
        == "jarvis.foo"
    assert csv_row_dict(["a", "b"], ["1"]) == {"a": "1", "b": ""}
    assert csv_row_dict(["a", ["bad"], "c"], ["1", "2", "3"]) \
        == {"a": "1", "c": "3"}
    assert artifact_filename("1.0", "https://h/jarvis-1.0.zip?x=1") \
        == "jarvis-1.0.zip"
    assert prefixes_or_default(None, ("/api",)) == ("/api",)
    assert observe_env_text({"x": "v"}, "x") == "v"
    assert env_flag({"x": "true"}, "x") is True
