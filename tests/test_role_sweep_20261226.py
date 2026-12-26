"""Role judgement sweep 2026-12-26 (docs/ROLE-SWEEP-20261226.md).

Collaboration role (chief/lead/member) had no single authority:
validate stripped but did not casefold (``Chief`` rejected,
stock row read back as default member losing the whole config),
``_is_chief_config`` bool()-ified ``is_chief`` so the string
``"false"`` granted the chief avatar to a member, and gateway
role reads compared raw strings so ``" Chief "`` was neither
chief for demotion nor for first-lead defaults.  Space role
writes likewise rejected ``" Owner "`` instead of normalizing.
"""
from __future__ import annotations

import pytest

from src.common.role_value import (
    bot_collaboration_role, is_chief_config,
    parse_collaboration_role)
from src.company_space.roles import parse_space_role
from src.workbench.advanced_config import (
    AdvancedConfigError, validate_advanced_config)
from src.workbench.store import RegistryFieldError, WorkbenchStore


def test_collaboration_role_authority():
    assert parse_collaboration_role("chief") == "chief"
    assert parse_collaboration_role(" Chief ") == "chief"
    assert parse_collaboration_role("LEAD") == "lead"
    assert parse_collaboration_role(" Observer ") == "member"
    assert parse_collaboration_role(None) == "member"
    assert parse_collaboration_role("  ") == "member"
    assert parse_collaboration_role(None, default=None) is None
    for bad in (["chief"], True, 1, "boss", "chief\nlead"):
        assert parse_collaboration_role(bad) is None, repr(bad)


def test_is_chief_config_role_wins():
    assert is_chief_config(
        {"identity": {"collaboration_role": " Chief "}}) is True
    # "false" string / 1 must not grant chief to a member.
    for flag in ("false", "yes", 1, True, ["chief"]):
        assert is_chief_config({"identity": {
            "collaboration_role": "member",
            "is_chief": flag}}) is False, repr(flag)
        assert is_chief_config({"identity": {
            "collaboration_role": "lead",
            "is_chief": flag}}) is False, repr(flag)
    # Legacy config with only a real boolean flag still reads chief;
    # string flag alone does not.
    assert is_chief_config({"identity": {"is_chief": True}}) is True
    assert is_chief_config({"identity": {"is_chief": "false"}}) is False
    assert is_chief_config({"identity": ["chief"]}) is False
    assert is_chief_config(None) is False
    assert bot_collaboration_role({"advanced_config": {
        "identity": {"collaboration_role": " Lead "}}}) == "lead"
    assert bot_collaboration_role({"advanced_config": {
        "identity": {"collaboration_role": "boss"}}}) == ""
    assert bot_collaboration_role({}) == ""


def test_validate_advanced_config_role_normalized():
    cfg = validate_advanced_config(
        {"identity": {"collaboration_role": " Chief "}})
    assert cfg["identity"] == {
        "position": "", "collaboration_role": "chief",
        "is_chief": True}
    cfg = validate_advanced_config(
        {"identity": {"collaboration_role": " Observer "}})
    assert cfg["identity"]["collaboration_role"] == "member"
    assert cfg["identity"]["is_chief"] is False
    for bad in (["chief"], True, "boss"):
        with pytest.raises(AdvancedConfigError):
            validate_advanced_config(
                {"identity": {"collaboration_role": bad}})


def test_space_role_authority():
    assert parse_space_role(" Owner ") == "owner"
    assert parse_space_role("ADMIN") == "admin"
    assert parse_space_role("viewer") == "viewer"
    for bad in (None, "", ["owner"], True, "boss"):
        assert parse_space_role(bad) is None, repr(bad)


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


def test_member_cannot_take_chief_avatar_via_flag(store):
    with pytest.raises(RegistryFieldError):
        store.create_bot("owner", {
            "name": "m", "avatar_id": "jarvis-family-00",
            "advanced_config": {"identity": {
                "collaboration_role": "member",
                "is_chief": "false"}}})
    bot = store.create_bot("owner", {
        "name": "c", "avatar_id": "jarvis-family-00",
        "advanced_config": {"identity": {
            "collaboration_role": " Chief "}}})
    assert bot["avatar_id"] == "jarvis-family-00"
    assert bot["advanced_config"]["identity"][
        "collaboration_role"] == "chief"
    assert bot["advanced_config"]["identity"]["is_chief"] is True
