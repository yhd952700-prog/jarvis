"""Invite-check-g 2026-12-28: residual new shapes.

- Identity: variant bullet/Z-notation/backslash spellings rode
  a valid row beside the bare name (catalog authority refused
  them on other faces, invite never delegated).
- Row keys: QP/variant-tail/wrapped duplicate keys beside the
  exact field were silently ignored, lone spellings read
  invalid; 200k garbage keys took seconds folding every key.
- Role: QP/variant-tail owner read invalid beside the
  entity/percent spelling that folded true.
- Hash/prefix/code: variant-colon hash read dead, small-caps/
  filler/variant-tail prefix read default, filler/VS code
  never matched.
- Invite token: encoded presented token never matched, and a
  stored uppercase/padded digest key row was unreachable.
"""
import hashlib
import time
from datetime import datetime, timedelta, timezone

import pytest

from src.common.invite_value import (
    code_prefix_or_default, one_time_code_or_none,
    stored_code_hash_or_empty)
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


def test_invite_identity_variant_spellings_refused():
    for bad in ("alice•bob", "alice⦂bob", "alice\\bob"):
        assert invite_row_clean(_row(principal=bad)) is None, bad
        assert invite_row_clean(_row(created_by=bad)) is None, bad
    for good in ("alice", "AT&T", "café", "alice.bob",
                 "mary-ann", "llama3:8b", "fish & chips"):
        clean = invite_row_clean(_row(principal=good))
        assert clean is not None and clean["principal"] == good, good


def test_invite_row_qp_wrapped_variant_keys():
    for key in ("princip=61l", "principal。", "[principal]",
                "«principal»"):
        # Exact + shadow duplicate is a conflict, never silent win.
        assert invite_row_clean({**_row(), key: "mallory"}) is None, key
        # Lone shadow spelling is the same field.
        row = {k: v for k, v in _row().items() if k != "principal"}
        row[key] = "alice"
        clean = invite_row_clean(row)
        assert clean is not None and clean["principal"] == "alice", key


def test_invite_row_garbage_keys_bounded_scan():
    row = {f"junk{i}": 1 for i in range(200000)}
    row.update(_row())
    start = time.time()
    clean = invite_row_clean(row)
    assert clean is not None and clean["principal"] == "alice"
    assert time.time() - start < 2.0


def test_invite_role_qp_variant_spelling_reads_true():
    assert invite_role_or_raise("own=65r") == "owner"
    assert invite_role_or_raise("owner。") == "owner"
    assert invite_row_clean(_row(role="own=65r"))["role"] == "owner"
    with pytest.raises(ValueError):
        invite_role_or_raise("superuser")


def test_hash_prefix_code_shadow_spellings():
    code = generate_code("AC")
    digest = hash_code(code)
    variant = digest.replace(":", "∶")
    assert stored_code_hash_or_empty(variant) == digest
    assert code_matches(code, variant) is True
    assert code_prefix_or_default("ᴀᴄ") == "AC"
    assert code_prefix_or_default("AㅤC") == "AC"
    assert code_prefix_or_default("AC。") == "AC"
    assert code_prefix_or_default("ac") == "LH"
    assert one_time_code_or_none("AC-ABㅤCD-1234") == "AC-ABCD-1234"
    assert one_time_code_or_none("AC-AB️CD-1234") == "AC-ABCD-1234"
    assert one_time_code_or_none("hello world") is None


def test_invite_token_encoded_and_digest_shadow_key():
    from src.gateway import a2a
    token = "abcDEF1234567890tokenXYZ"
    digest = hashlib.sha256(token.encode()).hexdigest()
    for presented in (token.replace("a", "&#97;", 1),
                      "%61" + token[1:], "=61" + token[1:]):
        state = {"invites": {digest: _row()}}
        assert a2a._find_invite(state, presented) is not None, presented
    for key in (digest.upper(), " " + digest + " "):
        state = {"invites": {key: _row()}}
        found = a2a._find_invite(state, token)
        assert found is not None and found["principal"] == "alice", key
