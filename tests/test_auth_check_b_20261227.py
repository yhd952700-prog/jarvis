"""Auth check b guards: API-key residual shapes fail-closed."""
import hashlib

import pytest

from src.security.api_keys import APIKey, APIKeyManager, KeyScope, KeyStatus

SECRET = "SECRET123"


def test_metadata_secret_dropped_deep_copy_bounded():
    m = APIKeyManager()
    meta = {"api_key": SECRET, "nested": {"token": SECRET, "ok": 1},
            "keep": {"a": 1}}
    key, _ = m.create_key("svc", metadata=meta)
    assert SECRET not in repr(key.metadata)
    assert key.metadata["nested"] == {"ok": 1}
    meta["keep"]["a"] = 99
    assert key.metadata["keep"] == {"a": 1}

    class Evil(dict):
        def items(self):
            raise RuntimeError(SECRET)
    with pytest.raises(ValueError) as ei:
        m.create_key("svc2", metadata=Evil(a=1))
    assert SECRET not in str(ei.value)
    with pytest.raises(ValueError):
        m.create_key("svc3", metadata={"x": "y" * 500000})
    with pytest.raises(ValueError) as ei:
        m.create_key("svc4", scopes=[SECRET])
    assert SECRET not in str(ei.value)


def test_tampered_status_scopes_not_valid():
    m = APIKeyManager()
    key, raw = m.create_key("svc")
    key.status = "active"  # str, not exact enum
    assert key.is_valid() is False
    assert m.validate_key(raw) is None
    key.status = KeyStatus.ACTIVE
    key.scopes = "admin"  # bare string substring trap
    assert key.has_scope(KeyScope.READ) is False
    assert key.has_scope(KeyScope.ADMIN) is False
    assert key.has_scope(["admin"]) is False
    key.scopes = [KeyScope.READ]
    assert key.has_scope(KeyScope.READ) is True
    assert key.has_scope(KeyScope.ADMIN) is False


def test_tampered_rows_do_not_crash_or_validate():
    m = APIKeyManager()
    key, raw = m.create_key("svc")
    m._keys = {"bad": {"api_key": SECRET}, **m._keys}
    assert m.validate_key(raw) is key
    assert m.validate_key("lhao_nope") is None
    assert [k.id for k in m.list_keys()] == [key.id]
    assert [k.id for k in m.list_keys(KeyScope.READ)] == [key.id]
    assert m.list_keys(scope=["admin"]) == []
    stats = m.get_key_stats()
    assert stats["total"] == 1 and SECRET not in repr(stats)
    assert m.get_key(["x"]) is None
    assert m.revoke_key(["x"]) is False
    with pytest.raises(KeyError) as ei:
        m.rotate_key({"api_key": SECRET})
    assert SECRET not in str(ei.value)

    class Fake(APIKey):
        def is_valid(self):
            return True
    fake = Fake(id="fake", name="f", status=KeyStatus.REVOKED,
                key_hash=hashlib.sha256(b"lhao_fake").hexdigest())
    m2 = APIKeyManager()
    m2._keys["fake"] = fake
    assert m2.validate_key("lhao_fake") is None


def test_parse_row_judged():
    row = {"id": "x" * 100000, "name": "n\nFAKE", "key_hash": "h",
           "scopes": ["admin"] * 10000, "status": "active",
           "metadata": {"api_key": SECRET}, "rotated_from": "y" * 100000}
    with pytest.raises(ValueError):
        APIKeyManager._parse_key_row(row)
    ok = APIKeyManager._parse_key_row(
        {"id": "ok", "name": "n", "key_hash": "h", "scopes": ["read", "read"],
         "status": "active", "metadata": {"api_key": SECRET, "a": 1},
         "expires_at": {"api_key": SECRET}, "rotated_from": ["x"]})
    assert ok.scopes == [KeyScope.READ]
    assert ok.metadata == {"a": 1}
    assert ok.rotated_from is None
    assert ok.is_valid() is False  # garbage expiry fail-closed


def test_serialize_and_init_judged():
    key = APIKey(id="k1", name="n", key_hash="h", status="active",
                 scopes="admin", metadata={"api_key": SECRET})
    with pytest.raises(ValueError) as ei:
        APIKeyManager._serialize_key(key)
    assert SECRET not in str(ei.value)
    with pytest.raises(ValueError) as ei:
        APIKeyManager(storage_path={"api_key": SECRET})
    assert SECRET not in str(ei.value)
    with pytest.raises(ValueError) as ei:
        APIKeyManager(master_key=SECRET)
    assert SECRET not in str(ei.value)
    m = APIKeyManager()
    assert m.validate_key("x" * 500000) is None
