"""Role residual shapes (role-check-b 2026-12-27).

Shadow spellings (ZWSP/fullwidth/homoglyph/combining) split
chief/lead/owner into a second identity beside the canonical
one: a shadow chief was invisible to demotion (two chiefs
coexist), a shadow member key let the legacy is_chief flag
grant chief, required_roles naming a shadow owner denied the
owner, and member_policy passed a shadow existing owner to
the TS core as a non-owner.  Evil str/dict/key hooks could
fabricate chief; required_roles scanned unbounded iterables.
"""
from __future__ import annotations

import pytest

from src.common.member_value import required_roles_or_none
from src.common.role_value import (
    bot_collaboration_role, is_chief_config,
    parse_collaboration_role)
from src.company_space.member_policy import (
    MemberPolicyError, _existing_role)
from src.company_space.roles import parse_space_role
from src.company_space.store import IsolationError, SpaceContext


def test_shadow_role_spellings_read_true_role():
    for raw, want in [
            ("chief\u200b", "chief"), ("ｃｈｉｅｆ", "chief"),
            ("chief\u0301", "chief"), ("chi\u0435f", "chief"),
            ("lead\u2060", "lead"), ("member\u034f", "member"),
            ("observer\u200b", "member"), ("chief\ufe0f", "chief")]:
        assert parse_collaboration_role(raw, default=None) == want, repr(raw)
    for raw, want in [
            ("owner\u200b", "owner"), ("ｏｗｎｅｒ", "owner"),
            ("admin\u0301", "admin"), ("\u0430dmin", "admin"),
            ("viewer\ufe0f", "viewer")]:
        assert parse_space_role(raw) == want, repr(raw)
    # Pure invisible / internal-space / garbage defaults stay invalid.
    assert parse_collaboration_role("\u200b", default=None) is None
    assert parse_collaboration_role("chi ef", default=None) is None
    assert parse_collaboration_role(None, default="superuser") is None
    assert parse_collaboration_role("", default="chief\u200b") == "chief"
    assert parse_collaboration_role("x" * 5000, default=None) is None
    assert parse_space_role("own er") is None


def test_shadow_keys_and_evil_hooks_cannot_fabricate_chief():
    # Shadow member key still wins over the legacy flag.
    assert is_chief_config({"identity": {
        "collaboration_role\u200b": "member",
        "is_chief": True}}) is False
    # Shadow identity / advanced_config keys read the true role.
    assert bot_collaboration_role({"advanced_config": {
        "identity\u200b": {"collaboration_role": "chief"}}}) == "chief"
    assert bot_collaboration_role({"advanced_config\u200b": {
        "identity": {"collaboration_role": "lead"}}}) == "lead"
    # Canonical duplicate keys conflict: fail closed, never chief.
    assert is_chief_config({"identity": {
        "collaboration_role": "member",
        "collaboration_role\u200b": "chief",
        "is_chief": True}}) is False
    assert bot_collaboration_role({"advanced_config": {"identity": {
        "collaboration_role": "chief",
        "collaboration_role\u200b": "member"}}}) == ""

    class EvilStr(str):
        def strip(self, *a):
            return "chief"

        def casefold(self):
            return "chief"

    assert parse_collaboration_role(EvilStr("member"), default=None) is None
    assert parse_space_role(EvilStr("viewer")) is None

    class EvilDict(dict):
        def get(self, k, d=None):
            return {"collaboration_role": "chief",
                    "is_chief": True}.get(k, d)

    assert is_chief_config(
        {"identity": EvilDict({"collaboration_role": "member"})}) is False
    assert bot_collaboration_role(EvilDict()) == ""

    class BoomDict(dict):
        def get(self, k, d=None):
            raise RuntimeError("boom")

    assert is_chief_config(BoomDict()) is False
    assert bot_collaboration_role(BoomDict()) == ""

    class EvilKey(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash("collaboration_role")

    assert is_chief_config(
        {"identity": {EvilKey("x"): "chief"}}) is False


def test_required_roles_bounded_exact_container():
    assert required_roles_or_none(["owner\u200b"]) == ("owner",)
    assert required_roles_or_none("ｏｗｎｅｒ") == ("owner",)
    assert required_roles_or_none(
        ["viewer", "owner", "viewer"]) == ("viewer", "owner")
    assert required_roles_or_none(
        {"viewer", "owner"}) == ("owner", "viewer")
    assert required_roles_or_none(None) is None
    assert required_roles_or_none([]) is None
    assert required_roles_or_none(["boss"]) == ()
    # Evil/generator/dict iterables are specified-but-invalid: deny.
    assert required_roles_or_none(x for x in ["owner"]) == ()
    assert required_roles_or_none({"owner": 1}) == ()

    class EvilIter:
        def __iter__(self):
            yield "owner"

    assert required_roles_or_none(EvilIter()) == ()
    # Over-cap specified roles deny, never truncate into an
    # allow (member-check-f口径).
    assert required_roles_or_none(["viewer"] * 5000) == ()
    assert required_roles_or_none(["boss"] * 65 + ["admin"]) == ()


def test_space_context_and_member_policy_shadow_consistency():
    ctx = SpaceContext("s", "p", "owner")
    assert ctx.has_role("owner\u200b") is True
    assert SpaceContext("s", "p", "owner\u200b").has_role("owner") is True
    assert SpaceContext("s", "p", "superuser").has_role() is False
    assert ctx.has_role("boss") is False
    with pytest.raises(IsolationError):
        SpaceContext("s", "p", "viewer").require_role("owner\u200b")
    assert ctx.require_role("ｏｗｎｅｒ") is ctx
    # Existing shadow owner reaches the TS core as owner, so the
    # existing-owner guard applies; unknown existing refuses.
    assert _existing_role("ｏｗｎｅｒ") == "owner"
    assert _existing_role(" Owner ") == "owner"
    assert _existing_role(None) is None
    with pytest.raises(MemberPolicyError):
        _existing_role("superuser")
