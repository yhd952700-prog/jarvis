"""Invite-check-e 2026-12-28: residual new shapes.

- Invite role face judged exact text only: " Owner ", OWNER and
  fullwidth/ZWSP/PUA spellings were refused while every other
  Space-role surface folds them via parse_space_role; a stored
  shadow-role row read invalid instead of the same role.
- Stored row consistency: used_at before created_at rode valid,
  and a 160-day created->expires window rode valid although
  create caps ttl_days at 90.
- One-time code: fullwidth/homoglyph presented spellings hashed
  differently from the issued code (never matched), while
  non-code text (spaces/punctuation/ß-expansion) hashed as a code.
- code_prefix_or_default returned a garbage default verbatim
  (dict rode into the generated code f-string).
- activation_expires_or_none returned the padded stamp verbatim
  into the stored record.
- a2a _find_invite: a garbage digest-key row shadowed a valid
  legacy plaintext-key row for the same presented token.
"""
from datetime import datetime, timedelta, timezone

import pytest

from src.common.invite_value import (
    activation_expires_or_none, code_prefix_or_default,
    one_time_code_or_none)
from src.common.token_value import invite_role_or_raise, invite_row_clean
from src.kernels.identity._accounts import code_matches, generate_code, hash_code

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


def test_invite_role_shadow_spellings_fold():
    for spelling in ("owner", " Owner ", "OWNER", "ｏｗｎｅｒ",
                     "own\u200ber", "own\ue000er", "admin ", " viewer"):
        assert invite_role_or_raise(spelling) == spelling.strip().lower() \
            .replace("ｏｗｎｅｒ", "owner").replace("\u200b", "") \
            .replace("\ue000", "")
    for garbage in ("superuser", "", None, 123, ["owner"], "own er"):
        with pytest.raises(ValueError):
            invite_role_or_raise(garbage)


def test_invite_row_shadow_role_normalizes():
    for spelling in (" Owner ", "OWNER", "ｏｗｎｅｒ", "own\u200ber"):
        clean = invite_row_clean(_row(role=spelling))
        assert clean is not None and clean["role"] == "owner"
    assert invite_row_clean(_row(role="superuser")) is None


def test_invite_row_stamp_consistency():
    # used_at before the invite existed is a forged row.
    assert invite_row_clean(_row(
        used=True,
        used_at=(NOW - timedelta(days=30)).isoformat())) is None
    # used_at after expiry likewise.
    assert invite_row_clean(_row(
        used=True,
        used_at=(NOW + timedelta(days=8)).isoformat())) is None
    # A window longer than the 90-day create cap never minted.
    assert invite_row_clean(_row(
        created_at=(NOW - timedelta(days=80)).isoformat(),
        expires_at=(NOW + timedelta(days=80)).isoformat())) is None
    # Legitimate rows keep passing, incl. a full 90-day window
    # and a used row stamped inside it.
    assert invite_row_clean(_row(
        expires_at=(NOW + timedelta(days=90)).isoformat())) is not None
    assert invite_row_clean(_row(
        used=True, used_at=NOW.isoformat())) is not None


def test_one_time_code_shadow_spellings_match():
    code = generate_code("AC")
    fullwidth = "".join(
        chr(ord(ch) + 0xFEE0) if "!" <= ch <= "~" else ch
        for ch in code)
    assert code_matches(fullwidth, hash_code(code)) is True
    assert code_matches(code.lower(), hash_code(code)) is True
    assert one_time_code_or_none("LH-\u0410BCD-1234") == "LH-ABCD-1234"
    # Non-code text never hashes as a code.
    for garbage in ("hello world", "AC-!!", "straße", "AC_X", "AC.X"):
        assert one_time_code_or_none(garbage) is None
        assert hash_code(garbage) == ""


def test_code_prefix_garbage_default_judged():
    assert code_prefix_or_default(None, default={"x": 1}) == "LH"
    assert code_prefix_or_default(None, default="lh") == "LH"
    assert code_prefix_or_default(None, default="RC") == "RC"
    assert code_prefix_or_default("AC") == "AC"


def test_activation_expires_padded_stamp_normalized():
    stamp = (NOW + timedelta(days=7)).isoformat()
    assert activation_expires_or_none("  " + stamp + "  ") == stamp


def test_find_invite_garbage_digest_does_not_shadow_legacy(monkeypatch):
    from src.gateway import a2a
    token = "invite-token-abc123"
    digest = a2a._invite_digest(token)
    state = {"invites": {digest: {"garbage": True}, token: _row()}}
    saved = []
    monkeypatch.setattr(a2a, "save_state", lambda s: saved.append(s))
    found = a2a._find_invite(state, token)
    assert found is not None and found["principal"] == "alice"
    assert state["invites"][digest]["principal"] == "alice"
    assert token not in state["invites"]
