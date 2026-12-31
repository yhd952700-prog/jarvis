"""Org check 2026-12-26 (docs/ORG-CHECK-20261226.md)."""
import pytest

from src.common.org_value import org_flag, org_sort_order, org_title_or_none
from src.gateway import org


def test_legacy_flag_and_sort_order_fail_closed():
    assert org_flag("false") is False
    assert org_flag(1) is True
    assert org_flag(True) is True
    assert org_flag(2) is False
    assert org_sort_order("abc") == 0
    assert org_sort_order(True) == 0
    assert org_sort_order(3) == 3


def test_title_judged_not_truncated():
    assert org_title_or_none(" Boss ") == "Boss"
    assert org_title_or_none("Boss\nInjected") is None
    assert org_title_or_none("x" * 121) is None
    assert org_title_or_none(["Boss"]) is None


def _node(nid, parent=None):
    return {"node_id": nid, "account_id": "a", "parent_id": parent,
            "kind": "department", "name": nid, "description": "",
            "sort_order": 0, "created_at": 1, "updated_at": 1,
            "created_by": ""}


def test_cycle_nodes_surface_in_tree():
    tree = org._build_tree([_node("x", "y"), _node("y", "x")], [])
    ids, stack = set(), list(tree)
    while stack:
        item = stack.pop()
        ids.add(item["node_id"])
        stack.extend(item["children"])
    assert ids == {"x", "y"}


def test_deep_tree_no_recursion():
    nodes = [_node(str(i), str(i - 1) if i else None) for i in range(2000)]
    tree = org._build_tree(nodes, [])
    assert tree and tree[0]["node_id"] == "0"


def test_request_strict_bool_and_title():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        org.AssignmentCreateRequest(is_lead="yes")
    with pytest.raises(ValidationError):
        org.AssignmentCreateRequest(title="a\nb")
    with pytest.raises(ValidationError):
        org.ImpactRequest(action="delete_node", cascade="yes")
