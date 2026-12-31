"""Invite-check-i 2026-12-28: residual new shapes.

- Role: wrapped/leet/dot-slash owner read unknown beside the
  QP/variant-tail spelling that folded true (invite-g).
- Row keys: synonym/non-ASCII namespace, Chinese-wrapped,
  leet and punctuation shadow keys beside the exact field
  were silently ignored; lone spellings read invalid.
- Activation status / code prefix / presented code:
  wrapped/leet/dot-slash spellings read refused/default/
  never-matching beside the fullwidth spelling that folded.
"""
from datetime import datetime, timedelta, timezone

import pytest

from src.common.invite_value import (
    activation_status_allowed, code_prefix_or_default,
    one_time_code_or_none)
from src.common.token_value import invite_role_or_raise, invite_row_clean

NOW = datetime.now(timezone.utc)


def _row(**over):
    row = {
        "principal": "alice", "role": "owner", "created_by": "bob",
        "created_at": NOW.isoformat(),
        "expires_at": (NOW + timedelta(days=7)).isoformat(),
        "used": False, "used_at": None,
    }
    row.update(over)
    return row


def test_invite_role_wrapped_leet_dot_slash_reads_true():
    for spelling in ("【owner】", "[owner]", "own3r", "o.wner",
                     "ow/ner"):
        assert invite_role_or_raise(spelling) == "owner", spelling
        assert invite_row_clean(_row(role=spelling))["role"] == "owner"
    with pytest.raises(ValueError):
        invite_role_or_raise("superuser")
    with pytest.raises(ValueError):
        invite_role_or_raise("owner member")


def test_invite_row_namespace_wrapped_leet_shadow_keys():
    for key in ("account:principal", "human密principal",
                "【principal】", "pr1ncipal", "principal#",
                "@principal"):
        assert invite_row_clean({**_row(), key: "mallory"}) is None, key
        row = {k: v for k, v in _row().items() if k != "principal"}
        row[key] = "alice"
        clean = invite_row_clean(row)
        assert clean is not None and clean["principal"] == "alice", key
    # Ordinary extra keys still never ride out, row stays valid.
    clean = invite_row_clean({**_row(), "author": "x",
                              "bank_account": "1"})
    assert clean is not None and "author" not in clean


def test_activation_status_wrapped_leet_dot_reads_true():
    for spelling in ("【active】", "act1ve", "a.ctive",
                     "【pending_approval】"):
        assert activation_status_allowed(spelling) is True, spelling
    assert activation_status_allowed("suspended") is False
    assert activation_status_allowed("active member") is False


def test_code_prefix_wrapped_dot_slash_leet_folds():
    for spelling in ("【AC】", "A.C", "A/C", "4C"):
        assert code_prefix_or_default(spelling) == "AC", spelling
    assert code_prefix_or_default("ac") == "LH"
    assert code_prefix_or_default("a.c") == "LH"


def test_presented_code_slash_wrapped_matches():
    assert one_time_code_or_none("AC.X") is None
    assert one_time_code_or_none("AC/ABCD/1234") == "AC-ABCD-1234"
    assert one_time_code_or_none("【AC-ABCD-1234】") == "AC-ABCD-1234"
    assert one_time_code_or_none("hello world") is None
