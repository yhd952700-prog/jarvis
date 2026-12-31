"""token-check-c guard: invite token residual surface."""
from __future__ import annotations

import json

import pytest

from src.gateway import a2a


@pytest.fixture()
def state_file(tmp_path, monkeypatch):
    path = tmp_path / "a2a_state.json"
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(path))
    return path


def test_create_invite_rejects_garbage(state_file):
    for kwargs in (
        {"principal": ["x"], "created_by": "owner"},
        {"principal": "", "created_by": "owner"},
        {"principal": "m", "created_by": {"x": 1}},
        {"principal": "m", "created_by": "owner", "role": "banana"},
        {"principal": "m", "created_by": "owner", "role": ["admin"]},
        {"principal": "m", "created_by": "owner", "ttl_days": True},
        {"principal": "m", "created_by": "owner", "ttl_days": 1.9},
        {"principal": "m", "created_by": "owner", "ttl_days": "7"},
        {"principal": "m", "created_by": "owner", "ttl_days": float("nan")},
    ):
        with pytest.raises(ValueError):
            a2a.create_invite(**kwargs)


def test_invite_status_garbage_rows_fail_closed(state_file):
    # invites container garbage / row garbage must not crash
    state_file.write_text(json.dumps({"invites": ["x"]}), encoding="utf-8")
    assert a2a.invite_status("t")["ok"] is False
    state_file.write_text(
        json.dumps({"invites": {a2a._invite_digest("t"): "garbage"}}),
        encoding="utf-8")
    assert a2a.invite_status("t")["ok"] is False
    # legacy row garbage
    state_file.write_text(json.dumps({"invites": {"t": "garbage"}}),
                          encoding="utf-8")
    assert a2a.invite_status("t")["ok"] is False
    # container token never str()-matched
    assert a2a.invite_status(["t"])["ok"] is False
    assert a2a.redeem_invite(None)["ok"] is False


def test_invite_status_cleans_riding_fields(state_file):
    # Live expiry: expiry-check-e caps stored invite stamps at
    # 90 days, so a 2999 fixture now reads invalid, not valid.
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    row = {
        "principal": "member1", "role": "viewer", "created_by": "owner",
        "created_at": now.isoformat(),
        "expires_at": (now + timedelta(days=7)).isoformat(),
        "used": False, "used_at": None,
        "token": "secret-riding", "approval_id": "appr-1",
        "extra": {"token": "nested"},
    }
    state_file.write_text(
        json.dumps({"invites": {a2a._invite_digest("t"): row}}),
        encoding="utf-8")
    status = a2a.invite_status("t")
    assert status["ok"] is True
    assert "token" not in status["invite"]
    assert "approval_id" not in status["invite"]
    assert "extra" not in status["invite"]
    redeemed = a2a.redeem_invite("t")
    assert redeemed["ok"] is True
    assert "token" not in redeemed["invite"]


def test_invite_used_false_string_not_valid(state_file):
    row = {
        "principal": "member1", "role": "viewer", "created_by": "owner",
        "created_at": "2026-12-01T00:00:00+00:00",
        "expires_at": "2999-01-01T00:00:00+00:00",
        "used": "false", "used_at": None,
    }
    state_file.write_text(
        json.dumps({"invites": {a2a._invite_digest("t"): row}}),
        encoding="utf-8")
    # ambiguous used flag must fail closed, never valid/redeemable
    assert a2a.invite_status("t")["ok"] is False
    assert a2a.redeem_invite("t")["ok"] is False
