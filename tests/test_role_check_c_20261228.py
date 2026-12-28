"""Role residual shapes (role-check-c 2026-12-28).

PUA/unassigned shadow spellings split chief/owner into a
second identity beside the canonical one (a PUA chief was
invisible to demotion, a PUA owner in required_roles denied
the owner); separator/camelCase/PUA key spellings of
collaboration_role/identity/advanced_config were ignored, so
an explicit member under a variant key let the legacy
is_chief flag grant chief; an evil str subclass read a file
viewer as writable member and fabricated a team-tool role.
"""
from __future__ import annotations

from src.common.file_value import judged_role
from src.common.member_value import required_roles_or_none
from src.common.role_value import (
    bot_collaboration_role, config_collaboration_role,
    config_role_specified, is_chief_config,
    parse_collaboration_role)
from src.company_space.roles import parse_space_role


def test_pua_unassigned_shadow_role_reads_true_role():
    for raw, want in [
            ("chief\ue000", "chief"), ("ch\ue000ief", "chief"),
            ("chief\u0378", "chief"), ("lead\uf8ff", "lead"),
            ("member\ue001", "member"), ("observer\ue000", "member")]:
        assert parse_collaboration_role(raw, default=None) == want, repr(raw)
    for raw, want in [
            ("owner\ue000", "owner"), ("own\u0378er", "owner"),
            ("admin\uf8ff", "admin"), ("viewer\ue000", "viewer")]:
        assert parse_space_role(raw) == want, repr(raw)
    assert required_roles_or_none(["owner\ue000"]) == ("owner",)
    assert is_chief_config({"identity": {
        "collaboration_role": "chief\ue000"}}) is True
    # Pure shadow glyphs / namespace spellings stay invalid.
    assert parse_collaboration_role("\ue000", default=None) is None
    assert parse_collaboration_role("role:chief", default=None) is None
    assert parse_space_role("\u0378") is None
    assert parse_space_role("role:owner") is None


def test_variant_keys_cannot_bypass_explicit_member():
    for key in ["collaboration-role", "collaboration.role",
                "collaborationRole", "collaboration role",
                "collaboration_role\ue000", "collaboration_role\u0378",
                "collaboration__role", "collaboration/role"]:
        cfg = {"identity": {key: "member", "is_chief": True}}
        assert is_chief_config(cfg) is False, key
        assert config_role_specified(cfg) is True, key
        assert config_collaboration_role(cfg) == "member", key
    # Variant identity / advanced_config keys are the same key:
    # a member there beside a canonical flag identity conflicts
    # fail-closed, and a chief there reads as chief (demotion
    # visibility), never a second identity.
    for key in ["identity-", "identity\ue000", "identity\u0378"]:
        assert is_chief_config(
            {key: {"collaboration_role": "member"},
             "identity": {"is_chief": True}}) is False, key
        assert bot_collaboration_role({"advanced_config": {
            key: {"collaboration_role": "chief"}}}) == "chief", key
    for key in ["advanced-config", "advancedConfig",
                "advanced_config\ue000"]:
        assert bot_collaboration_role({key: {"identity": {
            "collaboration_role": "chief"}}}) == "chief", key
    # Canonical + variant duplicate keys conflict: fail closed.
    assert is_chief_config({"identity": {
        "collaboration_role": "chief",
        "collaboration-role": "member",
        "is_chief": True}}) is False
    # Variant is_chief beside canonical False conflicts too.
    assert is_chief_config({"identity": {
        "is_chief": False, "isChief": True}}) is False


def test_evil_str_cannot_fabricate_file_or_tool_role():
    class EvilStr(str):
        def strip(self, *a):
            return ""

    # A viewer must never read as writable member.
    assert judged_role(EvilStr("viewer")) is None
    assert judged_role("viewer") == "viewer"
    assert judged_role("") == "member"
    assert judged_role(None) == "member"

    from src.ai.tools.kernel_tools import tools_for_role

    class EvilRole(str):
        def strip(self, *a):
            return "coder"

        def lower(self):
            return "coder"

    assert tools_for_role("p", EvilRole("reminder")) == []
    assert tools_for_role("p", "boss") == []
