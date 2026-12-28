"""Viewer residual shapes (viewer-check 2026-12-28).

Shadow/garbage Space roles read writable in the task-wall gate
(``roles[p] != "viewer"`` raw compare), duplicate member rows
last-won, garbage members crashed, shadow owner/principal
spellings were a second identity, shadow visibility/scope
spellings vanished, KnowledgeScope legacy-None disagreed with
Viewer, and garbage-prefix owners masked the real subtree.
"""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.ai.knowledge.memory import _can_read
from src.ai.knowledge.service import Viewer
from src.gateway.spaces import _can_act, _require_owner_or_root
from src.knowledge.documents import KnowledgeScope


def _ctx(principal="alice", is_root=False):
    return SimpleNamespace(
        principal=principal, is_root=is_root,
        can_read=lambda owner: False)


def _space(members, owner="bob"):
    return {"owner": owner, "members": members}


def test_shadow_and_garbage_viewer_roles_cannot_act():
    for role in ("viewer", "ｖｉｅｗｅｒ", "Viewer", " viewer ",
                 "view\u200ber", "vi\u0435wer", "banana", None.__class__):
        assert _can_act(_ctx(), _space(
            [{"principal": "alice", "role": role}])) is False, role
    # Historical empty-role default stays member (file authority).
    assert _can_act(_ctx(), _space(
        [{"principal": "alice", "role": ""}])) is True
    assert _can_act(_ctx(), _space(
        [{"principal": "alice", "role": "member"}])) is True
    assert _can_act(_ctx(), _space(
        [{"principal": "alice", "role": "ｍｅｍｂｅｒ"}])) is True


def test_duplicate_member_rows_least_privilege_and_no_crash():
    assert _can_act(_ctx(), _space([
        {"principal": "alice", "role": "viewer"},
        {"principal": "alice", "role": "member"}])) is False
    assert _can_act(_ctx(), _space([
        {"principal": "alice", "role": "member"},
        {"principal": "alice", "role": "viewer"}])) is False
    assert _can_act(_ctx(), _space([
        {"principal": "alice", "role": "member"},
        {"principal": "alice", "role": "banana"}])) is False
    for members in ("alice", {"principal": "alice"}, [123], None, 42):
        assert _can_act(_ctx(), {"owner": "bob",
                                 "members": members}) is False


def test_shadow_principal_and_owner_one_identity():
    assert _can_act(_ctx(), _space(
        [{"principal": "ａｌｉｃｅ", "role": "member"}])) is True
    assert _can_act(_ctx(), _space(
        [{"principal": "human:alice", "role": "viewer"}])) is False
    assert _can_act(_ctx(), _space([], owner="ａｌｉｃｅ")) is True
    _require_owner_or_root(_ctx(), _space([], owner="human:alice"))
    with pytest.raises(HTTPException):
        _require_owner_or_root(_ctx(), _space([], owner="ALICE"))


def test_shadow_visibility_and_memory_scope_fold():
    viewer = Viewer(principal="bob", subtree=("bob", "alice"),
                    space_id="")
    assert viewer.can_see("alice", "ｅｎｔｅｒｐｒｉｓｅ", "") is True
    assert viewer.can_see("alice", "ｔｅａｍ", "") is True
    assert viewer.can_see("alice", "ｐｒｉｖａｔｅ", "") is False
    assert viewer.can_see("alice", "banana", "") is False
    assert _can_read(viewer, "alice", "ｅｎｔｅｒｐｒｉｓｅ", "") is True
    assert _can_read(viewer, "alice", "ｐｅｒｓｏｎａｌ", "") is False
    assert _can_read(viewer, "alice", "banana", "") is False


def test_scope_legacy_none_matches_viewer():
    scope = KnowledgeScope(principal="alice", owners=("alice",),
                           space_id="")
    assert scope.covers_space(None) is True
    assert scope.covers("alice", None) is True
    assert scope.covers_space("sp-1") is False


def test_owners_garbage_prefix_does_not_mask_subtree():
    viewer = Viewer(
        principal="bob",
        subtree=tuple([123] * 1000 + ["alice"]), space_id="")
    assert "alice" in viewer.owners
    assert viewer.can_see("alice", "team", "") is True
