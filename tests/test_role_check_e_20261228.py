"""Role residual shapes (role-check-e 2026-12-28).

Encoded spellings split chief/owner into a second identity
beside the canonical one: shadow spellings folded to the
true role, but entity/percent/escape spellings read invalid,
so an encoded chief was invisible to demotion and an
encoded owner was denied by required_roles/invite.  An
encoded collaboration_role key was ignored entirely, so an
explicit member under it let the legacy is_chief flag grant
chief.  approval_space_visible judged its roles argument
raw (strip/lower), so a shadow/encoded owner never matched
the membership row, and evil/unbounded iterables were
iterated as-is.
"""
from __future__ import annotations

from src.common.member_value import required_roles_or_none
from src.common.role_value import (
    config_collaboration_role, config_role_specified,
    is_chief_config, parse_collaboration_role)
from src.company_space.roles import parse_space_role


def test_encoded_role_word_reads_true_role():
    for raw, want in [
            ("ch&#105;ef", "chief"), ("ch%69ef", "chief"),
            (r"ch\u0069ef", "chief"), ("ch&amp;#105;ef", "chief"),
            ("l&#101;ad", "lead"), ("memb&#101;r", "member"),
            ("observ&#101;r", "member")]:
        assert parse_collaboration_role(raw, default=None) == want, raw
    for raw, want in [
            ("own&#101;r", "owner"), ("own%65r", "owner"),
            (r"adm\u0069n", "admin"), ("view&#101;r", "viewer")]:
        assert parse_space_role(raw) == want, raw
    # Bare &/% prose and unknown words stay invalid.
    assert parse_collaboration_role("chief&", default=None) is None
    assert parse_space_role("own%er") is None
    assert required_roles_or_none(["own&#101;r"]) == ("owner",)
    assert required_roles_or_none("own%65r") == ("owner",)


def test_encoded_identity_key_is_same_key():
    cfg = {"identity": {"collaboration&#95;role": "member",
                        "is_chief": True}}
    assert config_collaboration_role(cfg) == "member"
    assert config_role_specified(cfg) is True
    assert is_chief_config(cfg) is False
    cfg = {"identity": {"%63ollaboration_role": "chief"}}
    assert config_collaboration_role(cfg) == "chief"
    assert is_chief_config(cfg) is True
    # Exact + encoded duplicate keys conflict fail-closed.
    cfg = {"identity": {"collaboration_role": "member",
                        "collaboration&#95;role": "chief",
                        "is_chief": True}}
    assert config_collaboration_role(cfg) == ""
    assert is_chief_config(cfg) is False


def test_approval_visibility_judges_roles(monkeypatch):
    import src.ai.approval as approval
    import src.company_space as company_space

    class _Store:
        def get_membership(self, space_id, principal):
            return {"role": "owner"}

    monkeypatch.setattr(
        company_space, "company_space_store_if_exists",
        lambda: _Store())
    for roles in ("owner", "own\u200ber", "own&#101;r",
                  ["admin", "own%65r"]):
        assert approval.approval_space_visible(
            "space1", ["alice"], roles) is True, roles
    # Specified-but-invalid / evil / unbounded deny, never widen.
    assert approval.approval_space_visible(
        "space1", ["alice"], ["own"]) is False
    assert approval.approval_space_visible(
        "space1", ["alice"], (r for r in ["owner"])) is False
    assert approval.approval_space_visible(
        "space1", ["alice"], ["junk"] * 100 + ["owner"]) is False
