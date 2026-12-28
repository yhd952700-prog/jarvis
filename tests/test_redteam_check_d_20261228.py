"""Redteam-check-d guards: space-isolation / impersonation /
old-data-poison residual shapes.

Enclosing-mark (Me / U+20D0-U+20F0) suffixes minted shadow
Space/bot/company identities beside the real ones (principal
face refused them since principal-check-j, space face did
not); joiner-spelled principals rode legacy-member and
file-map rows as a second ``alice`` while the company-owner
face refused them; homoglyph/enclosing manifest entries
presented two visually identical files in one Space.
"""
from src.common.member_value import member_row_out
from src.common.space_value import (
    auth_space_row_out,
    bot_id_or_none,
    file_map_row_out,
    legacy_member_row_out,
    manifest_or_none,
    rel_path_or_none,
    space_id_or_none,
    space_name_or_none,
)

ME = "\u20d0"


def test_enclosing_mark_shadow_space_ids_refused():
    assert space_id_or_none("space1" + ME) is None
    assert space_id_or_none("s1\u0488") is None
    assert bot_id_or_none("bot1" + ME) is None
    assert space_name_or_none("Acme" + ME) is None
    # Stored poison rows are skipped, never promoted.
    assert auth_space_row_out({
        "space_id": "s1" + ME, "company_id": "c1",
        "name": "Acme", "owner": "alice"}) is None
    assert member_row_out({
        "space_id": "s1" + ME, "principal_id": "alice",
        "role": "member"}) is None
    # Real identities survive.
    assert space_id_or_none("space-1") == "space-1"
    assert space_name_or_none("café 团队") == "café 团队"


def test_joiner_principal_not_second_member_or_owner():
    for shadow in ("alice\u200d", "alice\u200c", "al\u200dice"):
        assert legacy_member_row_out({
            "space_id": "s1", "principal": shadow,
            "role": "member"}) is None
        assert file_map_row_out({
            "owner": shadow, "space_id": "s1", "area": "private",
            "legacy_rel": "", "new_rel": "",
            "manifest": []}) is None
    assert legacy_member_row_out({
        "space_id": "s1", "principal": "café",
        "role": "member"})["principal"] == "café"


def test_manifest_shadow_files_one_identity():
    # Homoglyph twin is the same file, not a second one.
    assert manifest_or_none(
        ["data/a.txt", "data/\u0430.txt"]) == ["data/a.txt"]
    assert rel_path_or_none("data/a" + ME + ".txt") is None
    assert manifest_or_none(["data/a" + ME + ".txt"]) is None
    # Real distinct files survive.
    assert manifest_or_none(
        ["data/café.txt", "data/团队.txt"]) == [
            "data/café.txt", "data/团队.txt"]


def test_old_data_poison_rows_skipped_not_promoted():
    # Predecessor shapes re-attacked: joiner space id, homoglyph
    # owner, reserved owner stay refused on read faces.
    assert auth_space_row_out({
        "space_id": "s1\u200d", "company_id": "c1",
        "name": "Acme", "owner": "alice"}) is None
    assert auth_space_row_out({
        "space_id": "s1", "company_id": "c1",
        "name": "Acme", "owner": "\u0430lice"}) is None
    assert legacy_member_row_out({
        "space_id": "s1", "principal": "null",
        "role": "member"}) is None
