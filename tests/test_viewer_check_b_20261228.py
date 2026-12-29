"""Viewer residual new shapes (viewer-check-b 2026-12-28).

Encoded/shadow member-row keys hid a viewer row beside a member
row (write allowed), a garbage/duplicate prefix past the raw
10000-row scan hid the real viewer row, encoded/filler
visibility spellings read private beside the shadow spelling
that folded true, and garbage/duplicate prefixes past 10000
hid real owners/principals from the subtree.
"""
from types import SimpleNamespace

from src.common.knowledge_value import (
    judged_owners, judged_visibility_or_private)
from src.gateway.space_guard import viewer_space_principals
from src.gateway.spaces import _can_act, _is_space_owner

RANK = {"private": 0, "team": 1, "enterprise": 2}


def _ctx(principal="alice"):
    return SimpleNamespace(principal=principal, is_root=False,
                           can_read=lambda owner: False)


def _space(members, owner="bob"):
    return {"owner": owner, "members": members}


def test_encoded_shadow_member_keys_judged():
    member = {"principal": "alice", "role": "member"}
    for row in ({"princip&#97;l": "alice", "role": "viewer"},
                {"Principal": "alice", "role": "viewer"},
                {"principal": "alice", "rol&#101;": "viewer"},
                {"principal": "alice", "Role": "viewer"},
                {"principal": "alice", "role": "member",
                 "Role": "viewer"}):
        assert _can_act(_ctx(), _space([member, row])) is False, row
    # A lone encoded-key member row is the member, not nobody.
    assert _can_act(_ctx(), _space(
        [{"princip&#97;l": "alice", "rol&#101;": "member"}])) is True
    # Encoded space-level keys judge too; conflict fails closed.
    assert _can_act(_ctx(), {"own&#101;r": "alice",
                             "members": []}) is True
    assert _is_space_owner(_ctx(), {"owner": "bob",
                                    "Own&#101;r": "alice"}) is False
    assert _can_act(_ctx(), {"owner": "bob",
                             "memb&#101;rs": [
                                 {"principal": "alice",
                                  "role": "member"}]}) is True


def test_member_garbage_prefix_does_not_hide_viewer():
    garbage = [{"principal": f"g{i}!", "role": "member"}
               for i in range(10001)]
    dup = [{"principal": "alice", "role": "member"}] * 10001
    viewer = {"principal": "alice", "role": "viewer"}
    member = {"principal": "alice", "role": "member"}
    assert _can_act(_ctx(), _space([member] + garbage + [viewer])) is False
    assert _can_act(_ctx(), _space(dup + [viewer])) is False
    assert _can_act(_ctx(), _space(garbage + [member])) is True


def test_encoded_filler_visibility_folds():
    for value in ("enterpr&#105;se", "enterpr%69se",
                  "enter\u3164prise", "ｅｎｔｅｒｐｒｉｓｅ"):
        assert judged_visibility_or_private(value, RANK) == "enterprise", value
    assert judged_visibility_or_private("te&#97;m", RANK) == "team"
    assert judged_visibility_or_private("priv&#97;te", RANK) == "private"
    assert judged_visibility_or_private("banana", RANK) == "private"


def test_owners_garbage_prefix_past_scan():
    garbage = [f"g{i}!" for i in range(10001)]
    dup = ["alice"] * 10001
    assert "carol" in judged_owners(garbage + ["carol"])
    assert "carol" in judged_owners(dup + ["carol"])


def test_viewer_subtree_garbage_prefix_past_scan():
    viewer = SimpleNamespace(
        principal="alice", is_root=True, standalone=False,
        subtree=tuple([f"g{i}!" for i in range(10001)] + ["carol"]))
    assert "carol" in viewer_space_principals(viewer)
