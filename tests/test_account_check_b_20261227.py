"""Account check b 2026-12-27: account-tree residual faces.

2026-12-26 judged finance chart-of-accounts; invite/owner batches
judged stored rows, codes, grant collections and public_member.
This guards what remained in the pure tree faces: tree_view
character-splitting bare-string permissions / crashing on
container entries / recursing forever on a cycle, tree walks
crashing on unhashable principals and tampered non-node rows,
can_borrow_key calling two garbage identities the same account,
and the account-handle gate honouring only literal False.
"""
from __future__ import annotations

import pytest

from src.kernels.identity import _accounts as A
from src.integrations.paperclip.account_handle import (
    PaperclipAccountHandleDisabled, to_account_handle)

SECRET = "SECRET-ACCOUNT-CHECK-B"


def _root():
    return A.AccountNode(
        principal="root", parent_id=None, depth=0, root_id="root",
        permissions=frozenset({"account:read"}))


def _kid(**kw):
    base = dict(principal="kid", parent_id="root", depth=1,
                root_id="root", permissions=frozenset({"account:read"}))
    base.update(kw)
    return A.AccountNode(**base)


def test_tree_view_judged_projection():
    nodes = {"root": _root(),
             "kid": _kid(permissions="account:read"),
             "bad": _kid(principal="bad", permissions=[{"x": SECRET},
                                                       "account:read", 123],
                         status={"s": SECRET}, created_at=[SECRET])}
    view = A.tree_view(nodes, "root")
    kids = {c["principal"]: c for c in view["children"]}
    # bare string is never character-split into grants
    assert kids["kid"]["permissions"] == []
    # container entries dropped, valid kept, no crash, no repr ride
    assert kids["bad"]["permissions"] == ["account:read"]
    assert SECRET not in repr(view)
    assert kids["bad"]["status"] == "" and kids["bad"]["created_at"] == ""


def test_tree_view_cycle_and_garbage_root():
    a = A.AccountNode(principal="a", parent_id="b", depth=1, root_id="a")
    b = A.AccountNode(principal="b", parent_id="a", depth=1, root_id="a")
    view = A.tree_view({"a": a, "b": b}, "a")  # must terminate
    assert view["principal"] == "a"
    assert SECRET not in repr(A.tree_view({"root": _root()}, {"s": SECRET}))
    assert A.tree_view(None, "root")["children"] == []
    assert A.tree_view({"root": _root()}, ["root"])["children"] == []


def test_tree_walks_tampered_rows_no_crash():
    nodes = {"root": _root(), "kid": _kid(),
             "x": {"principal": "x"}, "y": None,
             "bad": _kid(principal={"s": SECRET})}
    assert A.subtree_of(nodes, "root") == ["root", "kid"]
    assert A.subtree_of(nodes, ["root"]) == []
    assert A.subtree_of(None, "root") == []
    assert A.account_path(nodes, "kid") == "/root/kid"
    assert A.account_path(nodes, ["kid"]) == ""
    assert A.can_manage(nodes, "root", "kid") is True
    assert A.can_manage(nodes, ["root"], "kid") is False
    assert A.is_direct_child(nodes, "root", ["kid"]) is False
    assert A.is_within_subtree(nodes, "root", {"s": SECRET}) is False
    assert A.detect_cycles(nodes) == []
    assert [n.principal for n in A.roots(nodes)] == ["root"]
    cyc = {"a": A.AccountNode(principal="a", parent_id="b", depth=1,
                              root_id="a"),
           "b": A.AccountNode(principal="b", parent_id="a", depth=1,
                              root_id="a")}
    assert sorted(A.detect_cycles(cyc)) == ["a", "b"]


def test_can_borrow_key_only_real_self():
    nodes = {"root": _root()}
    assert A.can_borrow_key(nodes, "root", "root") is True
    assert A.can_borrow_key(nodes, "human:root", "root") is True
    assert A.can_borrow_key(nodes, "root", "kid") is False
    for garbage in ("", None, {"s": SECRET}, ["root"], 123, True):
        assert A.can_borrow_key(nodes, garbage, garbage) is False


def test_account_handle_gate_only_real_bool():
    assert to_account_handle("abc") == "abc"
    assert to_account_handle("abc", enabled=True) == "abc"
    for garbage in (False, "false", 0, 1, [], {"s": SECRET}):
        with pytest.raises(PaperclipAccountHandleDisabled):
            to_account_handle("abc", enabled=garbage)
