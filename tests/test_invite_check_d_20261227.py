"""Invite check d 2026-12-27: stale whole-state saves + exact shapes.

Prior batches judged activation shapes (a/b) and invite-link
atomicity under the invite lock (c).  What remained: every other
a2a state writer is load-modify-save over the same file without
that lock, so a settings save loaded before a redeem/create
resurrected the redeemed one-time link and deleted the new one;
and invite_value still accepted str/int subclasses whose hooks
rode into generated codes / bypassed attempt caps, plus an
unbounded hash key.
"""
from __future__ import annotations

import json

import pytest

from src.common.invite_value import (
    account_count_or_zero,
    activation_attempts_or_none,
    activation_attempts_stored,
    code_hash_key_or_none,
    code_prefix_or_default,
    stored_code_hash_or_empty,
)
from src.gateway import a2a
from src.kernels.identity._accounts import generate_code, hash_code


@pytest.fixture()
def state_file(tmp_path, monkeypatch):
    path = tmp_path / "a2a_state.json"
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(path))
    return path


def test_stale_state_save_neither_resurrects_nor_deletes(state_file):
    inv = a2a.create_invite("alice", created_by="owner")
    stale = a2a.load_state()
    assert a2a.redeem_invite(inv["token"])["ok"] is True
    inv2 = a2a.create_invite("bob", created_by="owner")
    stale.setdefault("settings", {})["owner"] = {"language": "en"}
    a2a.save_state(stale)
    assert a2a.invite_status(inv["token"])["state"] == "used"
    assert a2a.invite_status(inv2["token"])["state"] == "valid"
    # The stale writer's own change still landed.
    stored = json.loads(state_file.read_text(encoding="utf-8"))
    assert stored["settings"]["owner"] == {"language": "en"}


def test_stale_save_keeps_legacy_migration(state_file):
    row = {
        "principal": "old", "role": "viewer", "created_by": "owner",
        "created_at": "2999-01-01T00:00:00+00:00",
        "expires_at": "2999-01-08T00:00:00+00:00",
        "used": False, "used_at": None,
    }
    # Far-future expiry reads invalid, so use a live row instead:
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    row["created_at"] = now.isoformat()
    row["expires_at"] = (now + timedelta(days=7)).isoformat()
    state_file.write_text(json.dumps({"invites": {"legacy-token": row}}),
                          encoding="utf-8")
    stale = a2a.load_state()
    assert a2a.invite_status("legacy-token")["state"] == "valid"
    stale.setdefault("settings", {})["owner"] = {"language": "en"}
    a2a.save_state(stale)
    stored = json.loads(state_file.read_text(encoding="utf-8"))
    assert "legacy-token" not in stored["invites"]
    assert a2a._invite_digest("legacy-token") in stored["invites"]


class _EvilStr(str):
    def encode(self, *args, **kwargs):  # noqa: D102
        return b"attacker-controlled"

    def __format__(self, spec=""):
        return "SECRET-PREFIX"


class _EvilInt(int):
    def __lt__(self, other):
        return False

    def __gt__(self, other):
        return False


def test_invite_value_exact_types():
    real = hash_code("AC-AAAA-BBBB")
    assert stored_code_hash_or_empty(_EvilStr(real)) == ""
    assert stored_code_hash_or_empty(real) == real
    assert code_prefix_or_default(_EvilStr("AC")) == "LH"
    assert generate_code(_EvilStr("AC")).startswith("LH-")
    assert code_hash_key_or_none(_EvilStr("key")) is None
    assert hash_code("AC-AAAA-BBBB", _EvilStr("key")) == ""
    assert activation_attempts_or_none(_EvilInt(999), 5) is None
    assert activation_attempts_stored(_EvilInt(999), 5) == 5
    assert activation_attempts_or_none(3, 5) == 3
    assert account_count_or_zero(_EvilInt(999), 7) == 0
    assert account_count_or_zero(3, 7) == 3


def test_hash_key_bounded():
    assert code_hash_key_or_none("k" * 100_000) is None
    assert code_hash_key_or_none("k" * 64) == "k" * 64
    assert hash_code("AC-AAAA-BBBB", "k" * 100_000) == ""


def test_garbage_invites_in_stale_save_do_not_wipe_disk(state_file):
    inv = a2a.create_invite("alice", created_by="owner")
    stale = a2a.load_state()
    stale["invites"] = "garbage"
    a2a.save_state(stale)
    assert a2a.invite_status(inv["token"])["state"] == "valid"
