"""Profile-check-d 2026-12-27 guards: profile_value residuals.

Residual after profile sweep/check/b/c: NFD/NFC and non-ASCII
space separators split one visual profile/registry identity into
shadow spellings, noncharacters rode display/prompt faces, a
name of only combining marks / variation selectors / joiners
was an invisible identity, the private cap/label tables were
the same dicts behind the exported read-only proxies (mutating
the private name widened judgement), and an avatar URL whose
segment was the NFC spelling of an NFD bot id read absent.
"""
from __future__ import annotations

import pytest

from src.common import profile_value as pv


def test_nfc_and_space_separator_fold():
    assert pv.profile_or_none("name", "cafe\u0301") == "caf\u00e9"
    assert pv.registry_or_none("space_id", "cafe\u0301") == "caf\u00e9"
    assert pv.judge_single_line("cafe\u0301", 64) == "caf\u00e9"
    assert pv.profile_for_prompt("name", "cafe\u0301") == "caf\u00e9"
    # Canonical length counts: 40 NFD e-acutes are 40 chars.
    assert pv.profile_or_none("name", "e\u0301" * 40) == "\u00e9" * 40
    for sep in ("\u00a0", "\u2000", "\u2007", "\u202f", "\u3000",
                "\u1680"):
        assert pv.registry_or_none(
            "space_id", f"al{sep}ice") == "al ice", hex(ord(sep))
        assert pv.profile_or_none("name", f"al{sep}ice") == "al ice"
    # Legitimate text stays: ZWJ emoji, accented names, CJK.
    assert pv.profile_or_none("name", "沉稳 😀") == "沉稳 😀"
    assert pv.profile_or_none("name", "caf\u00e9") == "caf\u00e9"


def test_noncharacters_and_invisible_only_names_refused():
    for bad in ("a\ufdd0b", "a\ufdefb", "a\ufffeb", "a\uffffb",
                "a\U0001fffeb", "a\U0010ffffb"):
        assert pv.profile_or_none("name", bad) is None, repr(bad)
        assert "\ufdd0" not in pv.profile_for_prompt("name", bad)
        assert pv.system_prompt_or_none(bad) is None, repr(bad)
    for invisible in ("\u0301", "\u0301\u0301", "\ufe0f",
                      "\u200d", "\u200c", "\u200d\ufe0f"):
        assert pv.profile_or_none("name", invisible) is None, \
            repr(invisible)
        assert pv.profile_for_prompt("name", invisible) == ""
        assert pv.avatar_url_or_empty(
            f"/v1/workbench/bots/{invisible}/avatar") == ""
    # A visible base with marks/selectors stays legitimate.
    assert pv.profile_or_none("name", "❤️") == "❤️"
    assert pv.profile_or_none("name", "e\u0301") == "\u00e9"


def test_cap_and_label_tables_immutable_both_names():
    for table in (pv.PROFILE_CAPS, pv._PROFILE_CAPS,
                  pv.REGISTRY_CAPS, pv._REGISTRY_CAPS,
                  pv.PROFILE_LABELS, pv._PROFILE_LABELS,
                  pv.REGISTRY_LABELS, pv._REGISTRY_LABELS):
        with pytest.raises(TypeError):
            table["name"] = 100000  # type: ignore[index]
    assert pv.profile_or_none("name", "x" * 5000) is None
    assert pv.PROFILE_CAPS["name"] == 64
    assert pv.REGISTRY_CAPS["shape"] == 32


def test_avatar_url_nfc_equivalent_bot_id():
    nfc_url = "/v1/workbench/bots/caf\u00e9/avatar"
    nfd_url = "/v1/workbench/bots/cafe\u0301/avatar"
    assert pv.avatar_url_or_empty(nfc_url, "cafe\u0301") == nfc_url
    assert pv.avatar_url_or_empty(nfd_url, "caf\u00e9") == nfd_url
    assert pv.avatar_url_or_empty(nfc_url, "other") == ""
    # Noncharacter segment never rides, even matching the bot id.
    bad = "/v1/workbench/bots/a\ufdd0b/avatar"
    assert pv.avatar_url_or_empty(bad, "a\ufdd0b") == ""
