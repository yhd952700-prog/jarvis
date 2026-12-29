"""Invite-check-f 2026-12-28: residual new shapes.

- Invite principal/created_by: entity/injection/filler/edge
  spellings and encoded/QP secrets rode a valid row beside the
  bare name while agent/workflow faces refused them.
- Stored row keys: a shadow/encoded duplicate key beside the
  exact field was silently ignored (second identity), and an
  encoded-only key row read invalid instead of the same field.
- Stored row stamps rode padded verbatim back out.
- One-time code: entity/percent/QP/Unicode-hyphen spellings of
  the issued code never matched.
- Stored code hash: uppercase-hex / SHA256: / padded spelling
  of the same digest read as no live code.
- Code prefix: fullwidth/padded/entity spelling read the
  default LH instead of the caller's prefix.
"""
from datetime import datetime, timedelta, timezone

import pytest

from src.common.invite_value import (
    code_prefix_or_default, one_time_code_or_none,
    stored_code_hash_or_empty)
from src.common.token_value import invite_row_clean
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


def test_invite_identity_second_spellings_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob", "alice#bob",
                "alice。bob", "ㅤㅤ", ".alice", "alice..bob",
                "[alice]", "%73k-1234567890abcdef1234567890abcdef",
                "=73k-1234567890abcdef1234567890abcdef"):
        assert invite_row_clean(_row(principal=bad)) is None, bad
        assert invite_row_clean(_row(created_by=bad)) is None, bad
    for good in ("alice", "AT&T", "café", "llama3:8b",
                 "alice.bob", "alice@example.com", "叶宏达",
                 "fish & chips", "100% coverage"):
        clean = invite_row_clean(_row(principal=good))
        assert clean is not None and clean["principal"] == good, good


def test_invite_create_identity_refused(monkeypatch):
    from src.gateway import a2a
    monkeypatch.setattr(a2a, "load_state", lambda: {"invites": {}})
    monkeypatch.setattr(a2a, "save_state", lambda s: None)
    for bad in ("alice&ampbob", "alice;bob", "ㅤㅤ"):
        with pytest.raises(ValueError):
            a2a.create_invite(bad, created_by="owner")
    inv = a2a.create_invite("alice", created_by="owner")
    assert inv["principal"] == "alice" and inv["token"]


def test_invite_row_shadow_keys():
    # Exact + shadow duplicate is a conflict, never silent win.
    assert invite_row_clean({**_row(), "Principal": "mallory"}) is None
    assert invite_row_clean(
        {**_row(), "princip&#97;l": "mallory"}) is None
    assert invite_row_clean({**_row(), "USED": True}) is None
    # Encoded-only spelling is the same field.
    row = {k: v for k, v in _row().items() if k != "principal"}
    row["princip&#97;l"] = "alice"
    clean = invite_row_clean(row)
    assert clean is not None and clean["principal"] == "alice"
    # Unrelated extra fields still never ride out.
    clean = invite_row_clean({**_row(), "note": "hi"})
    assert clean is not None and "note" not in clean


def test_invite_row_padded_stamps_normalized():
    created = NOW.isoformat()
    expires = (NOW + timedelta(days=7)).isoformat()
    clean = invite_row_clean(_row(
        created_at=" " + created + " ",
        expires_at="\t" + expires + " "))
    assert clean is not None
    assert clean["created_at"] == created
    assert clean["expires_at"] == expires
    clean = invite_row_clean(_row(
        used=True, used_at=" " + created + " "))
    assert clean is not None and clean["used_at"] == created


def test_one_time_code_encoded_spellings_match():
    code = generate_code("AC")
    for variant in (code.replace("-", "‐"),
                    code.replace("-", "‑"),
                    code.replace("-", "&#45;"),
                    code.replace("-", "%2D"),
                    code.replace("-", "=2D"),
                    code.replace("A", "&#65;", 1)):
        assert code_matches(variant, hash_code(code)) is True, variant
    assert one_time_code_or_none("AC‐ABCD-1234") == "AC-ABCD-1234"
    for garbage in ("hello world", "AC-!!", "straße", "AC_X"):
        assert one_time_code_or_none(garbage) is None


def test_stored_code_hash_shadow_spelling_canonical():
    code = generate_code("AC")
    digest = hash_code(code)
    for spelling in ("sha256:" + digest[7:].upper(),
                     "SHA256:" + digest[7:],
                     " " + digest + " "):
        assert stored_code_hash_or_empty(spelling) == digest
        assert code_matches(code, spelling) is True
    assert stored_code_hash_or_empty("sha256:banana") == ""
    assert stored_code_hash_or_empty({"x": 1}) == ""


def test_code_prefix_shadow_spelling_folds():
    assert code_prefix_or_default("ＡＣ") == "AC"
    assert code_prefix_or_default(" AC ") == "AC"
    assert code_prefix_or_default("A&#67;") == "AC"
    assert generate_code("ＡＣ").startswith("AC-")
    # Garbage / lowercase still read the judged default.
    assert code_prefix_or_default("ac") == "LH"
    assert code_prefix_or_default(None, default="lh") == "LH"
    assert code_prefix_or_default({"x": 1}) == "LH"
