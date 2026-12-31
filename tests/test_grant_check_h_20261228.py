"""Grant check h: permission grant/rule shadow spellings."""
from src.common.permission_value import (
    agent_ids_or_empty, grants_or_empty, operation_or_none,
    rules_or_empty)

CATS = {"files": ["read", "write"], "net": ["send"]}


class EvilDict(dict):
    def items(self):
        raise AssertionError("evil items hook ran")


def test_shadow_grant_spellings_one_identity():
    out = grants_or_empty(
        {"ｆiles": {"ｒead": "ｇranted"}}, CATS)
    assert out["files"]["read"] == "granted"
    assert grants_or_empty(EvilDict(), CATS)["files"]["read"] == "denied"
    assert grants_or_empty(
        {"files": EvilDict()}, CATS)["files"]["read"] == "denied"


def test_shadow_deny_rule_matches_real_operation():
    assert operation_or_none("ｄelete") == "delete"
    assert operation_or_none("dеlete") == "delete"  # Cyrillic е
    assert operation_or_none("删除") == "删除"
    assert rules_or_empty({"ｄelete": "ｄeny"}) == {"delete": "deny"}
    # Shadow duplicate cannot downgrade the deny.
    assert rules_or_empty(
        {"delete": "deny", "ｄelete": "auto"}) == {"delete": "deny"}
    assert rules_or_empty(EvilDict()) == {}


def test_shadow_agent_id_one_identity():
    assert agent_ids_or_empty(["ａlice"]) == {"alice"}
    assert agent_ids_or_empty(["аlice"]) == set()  # homoglyph
    assert agent_ids_or_empty("ａlice") == {"alice"}
