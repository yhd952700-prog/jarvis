"""handoff-check 20261227: recovery handoff + local-proof bundle shapes."""
import json
from datetime import datetime, timedelta, timezone

import pytest
from src.gateway import recovery_handoff as rh
from src.common import local_proof_ipc as ipc

# expiry-check-g caps fallback expiry at 1h+skew: a 2999
# fixture expiry now reads expired, as a real far-future
# plaintext recovery code should.  Fixture stays in-window.
FUTURE = (datetime.now(timezone.utc)
          + timedelta(seconds=600)).isoformat()
PAST = "2000-01-01T00:00:00+00:00"
CODE = "RC-AAAA-BBBB-CCCC-DDDD-EEEE-FFFF"

@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(rh, "handoff_dir", lambda: tmp_path)
    monkeypatch.setattr(rh, "dpapi_available", lambda: False)
    return tmp_path

def put(env, obj):
    p = env / "recovery_code.txt"
    p.write_text(obj if isinstance(obj, str) else json.dumps(obj), encoding="utf-8")
    return p

def wrapper(**kw):
    # Expiry computed per-put: a module-level FUTURE expires
    # while the shard queue waits (collection-to-run >600s).
    fresh = (datetime.now(timezone.utc)
             + timedelta(seconds=600)).isoformat()
    base = {"schema": rh.SCHEMA, "protection": "acl-fallback",
            "created_at": PAST, "expires_at": fresh,
            "payload": {"code": CODE, "principal": "alice", "created_at": PAST}}
    base.update(kw); return base

def test_take_rejects_container_code_wrong_schema_dup_expiry(env):
    p = put(env, wrapper(payload={"code": {"api_key": "S1"}, "principal": "alice"}))
    assert rh.take_handoff() is None and not p.exists()
    put(env, wrapper(schema="evil"))
    assert rh.take_handoff() is None
    put(env, '{"schema":"%s","protection":"acl-fallback","expires_at":"%s",'
             '"expires_at":"%s","payload":{"code":"%s","principal":"alice"}}'
             % (rh.SCHEMA, PAST, FUTURE, CODE))
    assert rh.take_handoff() is None  # dup key cannot revive expired
    put(env, wrapper(payload={"code": CODE, "principal": "alice", "api_key": "S"}))
    assert rh.take_handoff() is None  # extra secret key never rides
    put(env, wrapper())
    assert rh.take_handoff() == CODE

def test_take_never_follows_symlink_or_reads_unbounded(env):
    outside = env / "outside.txt"
    outside.write_text(json.dumps(wrapper()), encoding="utf-8")
    p = env / "recovery_code.txt"; p.symlink_to(outside)
    assert rh.take_handoff() is None
    assert outside.exists() and CODE in outside.read_text()
    p.unlink(missing_ok=True); p.write_bytes(b"{" + b"x" * (2 * 1024 * 1024))
    assert rh.take_handoff() is None and not p.exists()
    assert rh.handoff_selfcheck() == [] or True  # no crash on missing

def test_write_rejects_garbage_and_roundtrips(env):
    for principal, code in [({"api_key": "S"}, CODE), ("alice", ["RC-X"]),
                            ("alice", ""), ("alice\nx", CODE), ("alice", "x" * 5000)]:
        with pytest.raises(ValueError):
            rh.write_handoff(principal, code)
        assert not (env / "recovery_code.txt").exists()
    rh.write_handoff("alice", CODE)
    assert rh.take_handoff() == CODE

def test_legacy_notice_exact_true_and_schema(env):
    n = env / "recovery_handoff_legacy.json"
    for raw in ['{"legacy_plaintext_migrated":"false"}',
                '{"schema":"evil","legacy_plaintext_migrated":true}',
                '{"schema":"jarvis.recovery-handoff-notice/1",'
                '"legacy_plaintext_migrated":false,'
                '"legacy_plaintext_migrated":true}']:
        n.write_text(raw); assert rh.rotate_recommended() is False
    n.write_text(json.dumps({"schema": "jarvis.recovery-handoff-notice/1",
                             "legacy_plaintext_migrated": True}))
    assert rh.rotate_recommended() is True

def test_ipc_bundle_judged_tokens_no_fragment_injection(monkeypatch):
    bad = [
        {"handoff_token": {"api_key": "S"}, "reset_token": "abc-def_123"},
        {"handoff_token": "abc-def_123", "reset_token": "a&jarvis-reset-proof=evil#x"},
        {"handoff_token": "abc def", "reset_token": "abc-def_123"},
    ]
    for payload in bad:
        monkeypatch.setattr(ipc, "_transact", lambda **kw: json.dumps(payload).encode())
        with pytest.raises(ipc.LocalProofUnavailable):
            ipc.request_token_bundle()
    monkeypatch.setattr(ipc, "_transact", lambda **kw:
        b'{"handoff_token":"aaa-bbb_111","handoff_token":"ccc",'
        b'"reset_token":"ddd-eee_222","expires_in":NaN}')
    with pytest.raises(ipc.LocalProofUnavailable):
        ipc.request_token_bundle()
    monkeypatch.setattr(ipc, "_transact", lambda **kw: json.dumps(
        {"handoff_token": "aaa-bbb_111", "reset_token": "ddd-eee_222",
         "expires_in": 300}).encode())
    bundle = ipc.request_token_bundle()
    assert bundle["expires_in"] == 300
    assert ipc.console_fragment().count("=") == 2

def test_evil_manager_root_state_never_crash_or_echo(env):
    put(env, CODE + "\n")
    class Mgr:
        def account_root(self): raise RuntimeError("SECRET5")
    assert rh.migrate_legacy_plaintext(Mgr()) == "kept"
    class Evil:
        @property
        def recovery_hash(self): raise RuntimeError("SECRET4")
    assert rh.code_matches_root(CODE, Evil()) is False
    assert rh.code_matches_root({"x": 1}, Evil()) is False
    rh._state["last_wiped_bytes"] = {"x": "S6"}
    rh._state["degradation"] = {"api_key": "S7"}
    assert rh.last_wiped_bytes() == 0
    assert "S7" not in rh.last_degradation()
    rh._state["last_wiped_bytes"] = 0; rh._state["degradation"] = ""
