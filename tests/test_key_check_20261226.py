"""Key-check 2026-12-26: API key lifecycle fails closed.

Expired keys validated, revoked keys could be rotated back to
life, a stale manager resurrected a revoked key on save, bad
stored rows crashed load, and create accepted inf/negative
expiry and non-string names.
登记: docs/KEY-CHECK-20261226.md
"""
import json
import time

import pytest


def _mgr(tmp_path=None):
    from src.security.api_keys import APIKeyManager

    return APIKeyManager(
        storage_path=str(tmp_path / "keys.json") if tmp_path else None)


def test_expired_and_garbage_keys_never_validate():
    mgr = _mgr()
    key, raw = mgr.create_key("short", expires_in_days=1)
    assert mgr.validate_key(raw) is key
    key.expires_at = time.time() - 1
    assert mgr.validate_key(raw) is None
    key.expires_at = float("nan")
    assert mgr.validate_key(raw) is None
    assert mgr.validate_key(None) is None
    assert mgr.validate_key("") is None
    assert mgr.validate_key(12345) is None


def test_create_rejects_bad_name_scope_expiry_metadata():
    mgr = _mgr()
    for kwargs in (
        {"name": ""}, {"name": "  "}, {"name": 123},
        {"name": "a\nb"}, {"name": "x" * 129},
        {"name": "ok", "scopes": ["bogus"]},
        {"name": "ok", "scopes": [123]},
        {"name": "ok", "expires_in_days": 0},
        {"name": "ok", "expires_in_days": -1},
        {"name": "ok", "expires_in_days": True},
        {"name": "ok", "expires_in_days": float("inf")},
        {"name": "ok", "metadata": ["not-a-dict"]},
        {"name": "ok", "metadata": {"x": object()}},
    ):
        with pytest.raises((ValueError, TypeError)):
            mgr.create_key(**kwargs)
    assert mgr.list_keys() == []
    # Bare scope string is one scope, never split into characters.
    key, raw = mgr.create_key("ok", scopes="admin")
    assert [s.value for s in key.scopes] == ["admin"]
    assert mgr.validate_key(raw) is key


def test_revoked_or_expired_key_cannot_rotate_back():
    mgr = _mgr()
    key, raw = mgr.create_key("victim")
    assert mgr.revoke_key(key.id) is True
    with pytest.raises(ValueError):
        mgr.rotate_key(key.id)
    key2, _ = mgr.create_key("old", expires_in_days=1)
    key2.expires_at = time.time() - 1
    with pytest.raises(ValueError):
        mgr.rotate_key(key2.id)
    # Healthy rotation still works; old raw no longer validates.
    key3, raw3 = mgr.create_key("healthy")
    new_key, new_raw = mgr.rotate_key(key3.id)
    assert mgr.validate_key(raw3) is None
    assert mgr.validate_key(new_raw) is new_key


def test_stale_manager_cannot_resurrect_revoked_key(tmp_path):
    stale = _mgr(tmp_path)
    key, raw = stale.create_key("shared")
    other = _mgr(tmp_path)
    assert other.revoke_key(key.id) is True
    assert stale.validate_key(raw) is None
    reloaded = _mgr(tmp_path)
    assert reloaded.get_key(key.id).status.value == "revoked"
    assert reloaded.validate_key(raw) is None


def test_bad_stored_rows_do_not_crash_or_validate(tmp_path):
    path = tmp_path / "keys.json"
    path.write_text(json.dumps({"keys": [
        {"id": "bad-scope", "name": "n", "key_hash": "h",
         "scopes": ["bogus"], "status": "active"},
        {"id": "bad-status", "name": "n", "key_hash": "h",
         "scopes": ["read"], "status": "whatever"},
        {"name": "missing-id"},
        "not-a-dict",
        {"id": "ok", "name": "n", "key_hash": "h",
         "scopes": ["read"], "status": "active",
         "usage_count": "lots", "metadata": ["x"]},
    ]}))
    mgr = _mgr(tmp_path)
    assert mgr.get_key("bad-scope") is None
    assert mgr.get_key("bad-status") is None
    ok = mgr.get_key("ok")
    assert ok is not None and ok.usage_count == 0 and ok.metadata == {}
    assert mgr.validate_key("anything") is None
    # Writes refuse to overwrite a registry with malformed rows.
    from src.security.api_keys import APIKeyStoreError

    with pytest.raises(APIKeyStoreError):
        mgr.create_key("new")


def test_sole_manager_zero_expiry_is_not_permanent():
    from datetime import datetime, timedelta, timezone

    from src.security.api_keys import APIKeyManager

    mgr = APIKeyManager()
    for kwargs in ({"expires_in_days": 0}, {"expires_in_days": -5},
                   {"expires_in_days": True},
                   {"expires_at": datetime.now(timezone.utc) - timedelta(days=1)},
                   {"scopes": "banana"}, {"scopes": [123]}):
        with pytest.raises((ValueError, TypeError)):
            mgr.create_key("k", **kwargs)
    info, plaintext = mgr.create_key("k", expires_in_days=1)
    assert mgr.validate_key(plaintext) is info
