"""identity-check-c: _persistence account record normalize/canonical."""
from src.kernels.identity._persistence import (
    _canonical_account, _normalize_account_record as N)

SECRET = {"api_key": "SECRET123"}
HASH = "sha256:" + "a" * 64

def test_garbage_principal_never_mints_identity():
    for bad in (123, True, ["x"], SECRET, "alice\nbob", "x" * 100000, "role:admin"):
        r = N({"principal": bad})
        assert r["principal"] == "" and r["root_id"] == ""
        assert "SECRET123" not in str(r)

def test_parent_root_judged():
    r = N({"principal": "alice", "parent_id": ["bob"], "root_id": {"x": 1}})
    assert r["parent_id"] is None and r["root_id"] == "alice"
    r = N({"principal": "human:alice", "parent_id": "bob", "root_id": "carol"})
    assert (r["principal"], r["parent_id"], r["root_id"]) == ("alice", "bob", "carol")

def test_counters_bounded_no_crash():
    for field in ("depth", "security_epoch", "activation_attempts"):
        for bad in (True, float("inf"), float("nan"), 1e308, "5", ["1"], -3):
            r = N({"principal": "alice", field: bad})
            assert isinstance(r[field], int) and 0 <= r[field] <= 2**53
    assert N({"principal": "alice", "depth": 2})["depth"] == 2
    assert N({"principal": "alice", "activation_attempts": 99})["activation_attempts"] == 5

def test_hash_and_text_fields_no_repr():
    r = N({"principal": "alice", "activation_hash": SECRET,
           "recovery_hash": ["h"], "source": SECRET,
           "key_auth_source": ["k"], "created_at": SECRET,
           "activation_expires_at": SECRET})
    assert r["activation_hash"] == "" and r["recovery_hash"] == ""
    assert "SECRET123" not in str(r)
    assert r["activation_expires_at"] is None
    r = N({"principal": "alice", "activation_hash": HASH, "recovery_hash": HASH})
    assert r["activation_hash"] == HASH and r["recovery_hash"] == HASH

def test_canonical_no_crash_no_repr():
    out = _canonical_account({"principal": SECRET, "depth": float("inf"),
                              "activation_hash": SECRET, "parent_id": ["b"]})
    assert "SECRET123" not in out
    legit = {"principal": "alice", "depth": 1, "root_id": "alice",
             "activation_hash": HASH}
    assert _canonical_account(legit) == _canonical_account(dict(legit))
